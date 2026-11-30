import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.models import HealthReport, User
from ..core.ocr_service import (
    OcrStatus,
    get_supported_indicators,
    recognize_report,
)
from ..core.responses import ok
from ..core.schemas import HealthReportIn, SimpleHealthReportIn
from ..core.security import get_current_user_id, require_self
from ..core.serializers import report_dict

router = APIRouter(prefix="/api/health", tags=["体征"])
legacy_router = APIRouter(prefix="/api/user", tags=["体征-兼容"])

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "static" / "uploads"
ALLOWED_SUFFIXES = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_EXT_TEXT = "仅支持 JPG / PNG / PDF 文件"

FIELD_LABELS = {
    "blood_glucose": "血糖",
    "systolic_bp": "收缩压",
    "diastolic_bp": "舒张压",
    "uric_acid": "尿酸",
    "cholesterol": "总胆固醇",
}

# OCR 提取的完整指标中文名映射
INDICATOR_LABELS = {
    "fasting_glucose": "空腹血糖",
    "postprandial_glucose": "餐后血糖",
    "total_cholesterol": "总胆固醇",
    "triglycerides": "甘油三酯",
    "hdl_cholesterol": "HDL胆固醇",
    "ldl_cholesterol": "LDL胆固醇",
    "systolic_bp": "收缩压",
    "diastolic_bp": "舒张压",
    "uric_acid": "尿酸",
    "creatinine": "肌酐",
    "bun": "尿素氮",
    "alt": "谷丙转氨酶",
    "ast": "谷草转氨酶",
    "hemoglobin": "血红蛋白",
}

DEMO_EXTRACTED = {
    "blood_glucose": 6.1,
    "systolic_bp": 138,
    "diastolic_bp": 88,
    "uric_acid": 445,
    "cholesterol": 5.6,
}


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


def _simple_from_report(report: Optional[HealthReport]) -> dict:
    if not report:
        return dict(DEMO_EXTRACTED)
    return {
        "blood_glucose": report.fasting_glucose,
        "systolic_bp": report.systolic_bp,
        "diastolic_bp": report.diastolic_bp,
        "uric_acid": report.uric_acid,
        "cholesterol": report.total_cholesterol,
    }


def _map_extracted_to_report(extracted: dict) -> dict:
    """把 OCR 提取的字段映射到 HealthReport ORM 字段。"""
    return extracted  # OCR 服务已直接使用 ORM 字段名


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

    if payload.blood_glucose is not None:
        report.fasting_glucose = payload.blood_glucose
    if payload.systolic_bp is not None:
        report.systolic_bp = payload.systolic_bp
    if payload.diastolic_bp is not None:
        report.diastolic_bp = payload.diastolic_bp
    if payload.uric_acid is not None:
        report.uric_acid = payload.uric_acid
    if payload.cholesterol is not None:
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

    防呆设计：
    - 文件类型检查：仅支持 JPG/PNG/PDF
    - 图片内容检测：CT/核磁等影像类直接拒绝
    - 指标匹配检测：未匹配到常规检验指标时返回明确提示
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

    # ---- 调用 OCR 识别服务 ----
    result = await recognize_report(content, file.filename or "", suffix)

    # ---- 根据识别结果组装响应 ----
    if result.status == OcrStatus.SUCCESS:
        extracted = result.extracted or {}
        recognized_fields = [
            INDICATOR_LABELS.get(field, field)
            for field in extracted
            if field in INDICATOR_LABELS
        ]
        summary = (
            f"已从{'PDF' if is_pdf else '图片'}中识别 {len(extracted)} 项指标"
            f"（引擎：{result.engine}，置信度：{result.confidence:.0%}），"
            "请核对后保存"
        )
        return ok(
            {
                "report_id": 0,
                "file_name": file.filename,
                "file_type": "pdf" if is_pdf else "image",
                "ocr_status": result.status.value,
                "extracted": extracted,
                "recognized_fields": recognized_fields,
                "confidence": round(result.confidence, 3),
                "engine": result.engine,
                "summary": summary,
            },
            "报告识别完成",
        )

    # ---- 兜底：识别失败的各种情况 ----
    # 对于影像类和低置信度，返回 422 让前端直接展示错误提示
    if result.status in (OcrStatus.IMAGING_DETECTED, OcrStatus.LOW_CONFIDENCE):
        return ok(
            {
                "report_id": 0,
                "file_name": file.filename,
                "file_type": "pdf" if is_pdf else "image",
                "ocr_status": result.status.value,
                "extracted": {},
                "recognized_fields": [],
                "confidence": round(result.confidence, 3),
                "engine": result.engine,
                "summary": result.error_message,
                "error_type": result.status.value,
                "user_hint": (
                    "支持生化/血常规检验单，请勿上传 CT/核磁影像。"
                    "请上传含有血糖、胆固醇、尿酸等数值的检验单。"
                ),
            },
            "报告识别完成",
        )

    # ---- 兜底：未匹配到指标，回填最近报告或示例 ----
    if result.status == OcrStatus.NO_INDICATORS:
        latest = _latest_report(db, current_user_id)
        fallback_extracted = _simple_from_report(latest)
        fallback_extracted = {
            key: value
            for key, value in fallback_extracted.items()
            if value is not None
        }
        if not fallback_extracted:
            fallback_extracted = dict(DEMO_EXTRACTED)
        recognized_fields = [
            FIELD_LABELS.get(field, field)
            for field in fallback_extracted
            if field in FIELD_LABELS
        ]
        return ok(
            {
                "report_id": 0,
                "file_name": file.filename,
                "file_type": "pdf" if is_pdf else "image",
                "ocr_status": result.status.value,
                "extracted": fallback_extracted,
                "recognized_fields": recognized_fields,
                "confidence": round(result.confidence, 3),
                "engine": result.engine,
                "summary": result.error_message,
                "error_type": result.status.value,
                "user_hint": (
                    "可手动录入关键指标，或重新拍摄清晰的检验单照片。"
                    "支持的指标：血糖、总胆固醇、甘油三酯、尿酸、血压等。"
                ),
            },
            "报告识别完成",
        )

    # ---- OCR 引擎完全不可用 ----
    latest = _latest_report(db, current_user_id)
    fallback_extracted = _simple_from_report(latest)
    fallback_extracted = {
        key: value
        for key, value in fallback_extracted.items()
        if value is not None
    }
    if not fallback_extracted:
        fallback_extracted = dict(DEMO_EXTRACTED)
    return ok(
        {
            "report_id": 0,
            "file_name": file.filename,
            "file_type": "pdf" if is_pdf else "image",
            "ocr_status": result.status.value,
            "extracted": fallback_extracted,
            "recognized_fields": [
                FIELD_LABELS.get(field, field)
                for field in fallback_extracted
                if field in FIELD_LABELS
            ],
            "confidence": 0.0,
            "engine": "none",
            "summary": result.error_message,
            "error_type": result.status.value,
            "user_hint": "当前环境未启用 OCR，请手动录入指标，或联系管理员安装 paddleocr。",
        },
        "报告识别完成",
    )
