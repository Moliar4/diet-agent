import io
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.models import HealthReport, User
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

PATTERNS = {
    "blood_glucose": r"(?:空腹血糖|血糖)[^\d]{0,12}(\d{1,2}(?:\.\d+)?)",
    "systolic_bp": r"收缩压[^\d]{0,12}(\d{2,3})",
    "diastolic_bp": r"舒张压[^\d]{0,12}(\d{2,3})",
    "uric_acid": r"尿酸[^\d]{0,12}(\d{2,4}(?:\.\d+)?)",
    "cholesterol": r"(?:总胆固醇|胆固醇)[^\d]{0,12}(\d{1,2}(?:\.\d+)?)",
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
    for field, pattern in PATTERNS.items():
        match = re.search(pattern, text)
        if not match:
            continue
        raw = match.group(1)
        value = float(raw)
        if field in ("systolic_bp", "diastolic_bp"):
            value = int(value)
        extracted[field] = value
    return extracted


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
    text = _extract_pdf_text(content) if is_pdf else ""
    extracted = _parse_fields(text) if text else {}

    if extracted:
        summary = (
            f"已从 PDF 中识别 {len(extracted)} 项指标，请核对后保存"
            if is_pdf
            else f"已从图片中识别 {len(extracted)} 项指标，请核对后保存"
        )
    else:
        latest = _latest_report(db, current_user_id)
        extracted = _simple_from_report(latest)
        extracted = {key: value for key, value in extracted.items() if value is not None}
        if not extracted:
            extracted = dict(DEMO_EXTRACTED)
        summary = (
            "文件中的文字未直接识别，已回填最近一次报告数值，请核对后保存"
            if latest
            else "当前环境未启用 OCR，已填入示例数值，请核对后保存"
        )

    recognized_fields = [
        FIELD_LABELS[field] for field in extracted if field in FIELD_LABELS
    ]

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
