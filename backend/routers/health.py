import io
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from agent.workflows.nutrition_agent import extract_json

from ..core import ocr_client
from ..core.config import settings
from ..core.database import get_db
from ..core.models import HealthReport, User
from ..core.ocr_service import get_supported_indicators
from ..core.responses import ok
from ..core.schemas import HealthReportIn, SimpleHealthReportIn
from ..core.security import get_current_user_id, require_self
from ..core.serializers import report_dict

router = APIRouter(prefix="/api/health", tags=["体征"])
legacy_router = APIRouter(prefix="/api/user", tags=["体征-兼容"])

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "static" / "uploads"
ALLOWED_SUFFIXES = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_EXT_TEXT = "仅支持 JPG / PNG / WEBP / PDF 检验单文件"

FIELD_LABELS = {
    "blood_glucose": "血糖",
    "systolic_bp": "收缩压",
    "diastolic_bp": "舒张压",
    "uric_acid": "尿酸",
    "cholesterol": "总胆固醇",
}

PATTERNS = {
    "blood_glucose": r"(?:空腹血糖|血糖)[^\d]{0,12}(\d{1,2}(?:\.\d+)?)",
    "systolic_bp": r"收缩压[^\d]{0,12}(\d{2,3})",
    "diastolic_bp": r"舒张压[^\d]{0,12}(\d{2,3})",
    "uric_acid": r"尿酸[^\d]{0,12}(\d{2,4}(?:\.\d+)?)",
    "cholesterol": r"(?:总胆固醇|胆固醇)[^\d]{0,12}(\d{1,2}(?:\.\d+)?)",
}

# 视觉模型返回 JSON 后做范围校验，避免把参考值、编号等误当成指标。
FIELD_RANGES = {
    "blood_glucose": (1.0, 30.0),
    "systolic_bp": (60, 250),
    "diastolic_bp": (30, 150),
    "uric_acid": (50.0, 1000.0),
    "cholesterol": (0.5, 20.0),
}
INT_FIELDS = {"systolic_bp", "diastolic_bp"}


def _latest_report(db: Session, user_id: int) -> Optional[HealthReport]:
    return (
        db.query(HealthReport)
        .filter(HealthReport.user_id == user_id)
        .order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
        .first()
    )


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _extract_pdf_text(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(io.BytesIO(content))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""


def _parse_fields(text: str) -> dict:
    extracted = {}

    # 体检汇总里常见「血压 117/76mmHg」的写法，单独解析。
    for match in re.finditer(
        r"(?:血压|收缩压)\s*[^\d]{0,6}(\d{2,3})\s*[/／]\s*(\d{2,3})", text
    ):
        systolic, diastolic = int(match.group(1)), int(match.group(2))
        if 60 <= systolic <= 250 and 30 <= diastolic <= 150 and systolic > diastolic:
            extracted["systolic_bp"] = systolic
            extracted["diastolic_bp"] = diastolic
            break

    for field, pattern in PATTERNS.items():
        match = re.search(pattern, text)
        if not match:
            continue
        raw = match.group(1)
        value = float(raw)
        if field in INT_FIELDS:
            value = int(value)
        extracted[field] = value
    return extracted


def _to_number(value) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group(0)) if match else None


def _coerce_fields(data) -> dict:
    """把视觉模型返回的 JSON 或正则结果校验成合法指标。"""
    if not isinstance(data, dict):
        return {}
    extracted = {}
    for field, (low, high) in FIELD_RANGES.items():
        value = _to_number(data.get(field))
        if value is None or not (low <= value <= high):
            continue
        extracted[field] = int(value) if field in INT_FIELDS else round(value, 1)

    # 血压必须成对且收缩压高于舒张压才可用。
    systolic = extracted.get("systolic_bp")
    diastolic = extracted.get("diastolic_bp")
    if systolic is None or diastolic is None or systolic <= diastolic:
        extracted.pop("systolic_bp", None)
        extracted.pop("diastolic_bp", None)
    return extracted


def _fields_from_reply(reply: Optional[str]) -> dict:
    """优先按模型返回的 JSON 取指标；格式异常时退回正则解析。"""
    if not reply:
        return {}
    extracted = _coerce_fields(extract_json(reply))
    return extracted or _coerce_fields(_parse_fields(reply))


@router.get("/supported-indicators")
def supported_indicators():
    """返回 OCR 支持识别的检验指标列表，供前端展示输入规范引导。

    注意：此路由必须定义在 /{user_id} 动态路由之前，否则会被 {user_id} 匹配拦截。
    """
    return ok(
        {
            "indicators": get_supported_indicators(),
            "supported_types": ["生化检验单", "血常规检验单"],
            "unsupported_types": ["CT影像", "核磁共振", "X光片", "超声影像"],
            "hint": "支持生化/血常规检验单，请勿上传 CT/核磁影像",
        },
        "支持的检验指标列表",
    )


@router.post("/{user_id}")
def save_report(
    user_id: int,
    payload: HealthReportIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    _get_user(db, user_id)
    report = _latest_report(db, user_id)
    if not report:
        report = HealthReport(user_id=user_id)
        db.add(report)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(report, field, value)
    db.commit()
    db.refresh(report)
    return ok(report_dict(report), "指标已保存")


@router.get("/{user_id}")
def get_report(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    return ok(report_dict(_latest_report(db, user_id)))


@router.get("/{user_id}/history")
def report_history(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    reports = (
        db.query(HealthReport)
        .filter(HealthReport.user_id == user_id)
        .order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
        .all()
    )
    return ok([report_dict(report) for report in reports])


@legacy_router.post("/health-report")
def save_simple_report(
    payload: SimpleHealthReportIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    _get_user(db, current_user_id)
    report = _latest_report(db, current_user_id)
    if not report:
        report = HealthReport(user_id=current_user_id, report_name="手动录入")
        db.add(report)

    # 指标均为选填：请求里带了该字段（包括显式 null）就更新，
    # 留空表示报告中没有该项，可以覆盖旧值；完全没带则保持原值。
    provided = payload.model_fields_set
    if "blood_glucose" in provided:
        report.fasting_glucose = payload.blood_glucose
    if "systolic_bp" in provided:
        report.systolic_bp = payload.systolic_bp
    if "diastolic_bp" in provided:
        report.diastolic_bp = payload.diastolic_bp
    if "uric_acid" in provided:
        report.uric_acid = payload.uric_acid
    if "cholesterol" in provided:
        report.total_cholesterol = payload.cholesterol

    if payload.goals:
        user = _get_user(db, current_user_id)
        user.health_goals = [
            item.strip()
            for item in re.split(r"[,，、/\s]+", payload.goals)
            if item.strip()
        ]

    db.commit()
    db.refresh(report)
    return ok(report_dict(report), "保存成功")


@legacy_router.get("/health-report")
def get_simple_report(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    return ok(report_dict(_latest_report(db, current_user_id)))


@legacy_router.post("/health-report/upload")
async def upload_report(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    """上传体检报告图片/PDF，使用 OCR 识别结构化指标。

    有文字层的 PDF 先用 pypdf 解析；扫描版 PDF 用 PyMuPDF 逐页渲染，
    再交给视觉模型按固定 JSON 提取。识别不到指标时返回 400 和明确提示，
    不回填最近报告或示例数值。
    """
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail=ALLOWED_EXT_TEXT)

    content = await file.read()
    max_bytes = settings.UPLOAD_MAX_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"文件不能超过 {settings.UPLOAD_MAX_MB}MB",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_name = f"{uuid.uuid4().hex}{suffix}"
    (UPLOAD_DIR / saved_name).write_bytes(content)

    is_pdf = suffix == ".pdf"
    extracted = {}

    if is_pdf:
        text = _extract_pdf_text(content)
        if text:
            extracted = _coerce_fields(_parse_fields(text))
        # 扫描版 PDF 没有文字层：逐页渲染成图片，交给视觉模型按 JSON 提取。
        if not extracted:
            pages = await ocr_client.extract_pdf_pages(content)
            for page in pages:
                extracted.update(_fields_from_reply(page))
            if not extracted and pages:
                extracted = _coerce_fields(_parse_fields("\n".join(pages)))
    else:
        reply = await ocr_client.extract_text(content, file.content_type)
        extracted = _fields_from_reply(reply)

    if not extracted:
        if is_pdf:
            detail = (
                "未从 PDF 中识别到常规检验单指标，请确认上传的是血常规 / 生化 / 尿常规检验单"
                "（当前支持血糖、血压、尿酸、总胆固醇；CT、核磁、B 超影像无法识别）"
            )
        else:
            detail = (
                "未检测到常规检验单指标，请确认上传的是血常规 / 生化 / 尿常规检验单"
                "（当前支持血糖、血压、尿酸、总胆固醇；CT、核磁、B 超影像无法识别）"
            )
        raise HTTPException(status_code=400, detail=detail)

    recognized_fields = [
        FIELD_LABELS[field] for field in extracted if field in FIELD_LABELS
    ]
    summary = (
        f"已从 {'PDF' if is_pdf else '图片'} 中识别 {len(recognized_fields)} 项指标，请核对后保存"
    )

    return ok(
        {
            "report_id": 0,
            "file_name": file.filename,
            "file_type": "pdf" if is_pdf else "image",
            "extracted": extracted,
            "recognized_fields": recognized_fields,
            "summary": summary,
        },
        "报告识别完成",
    )
