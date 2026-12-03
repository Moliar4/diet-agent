from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from types import SimpleNamespace

from ..core.database import get_db
from ..core.models import User, WeightLog
from ..core.nutrition import compute_target
from ..core.responses import ok
from ..core.schemas import TargetPreviewIn, UserCreate, UserUpdate
from ..core.security import (
    get_current_user_id,
    hash_password,
    require_self,
)
from ..core.serializers import user_dict

router = APIRouter(prefix="/api/users", tags=["用户"])


@router.post("/target-preview")
def target_preview(payload: TargetPreviewIn):
    """注册页实时试算：不写库，只返回公式结果。"""
    fake = SimpleNamespace(
        gender=payload.gender,
        age=payload.age,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        target_weight_kg=payload.target_weight_kg,
        goal_type=payload.goal_type,
        training_intensity=payload.training_intensity,
        activity_level=payload.activity_level or "light",
        target_date=payload.target_date,
    )
    return ok(compute_target(fake), "试算完成")


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


@router.post("/")
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        email=payload.email,
        gender=payload.gender,
        age=payload.age,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        target_weight_kg=payload.target_weight_kg,
        health_goals=payload.health_goals or [],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return ok(user_dict(user), "用户创建成功")


@router.get("/{user_id}")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    return ok(user_dict(_get_user(db, user_id)))


@router.put("/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    user = _get_user(db, user_id)
    old_weight = user.weight_kg
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    if "weight_kg" in payload.model_dump(exclude_unset=True) and user.weight_kg != old_weight:
        db.add(WeightLog(user_id=user.id, weight_kg=user.weight_kg, source="manual"))
        user.last_weight_update = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return ok(user_dict(user), "资料已更新")


@router.get("/{user_id}/weight-logs")
def weight_logs(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    rows = (
        db.query(WeightLog)
        .filter(WeightLog.user_id == user_id)
        .order_by(WeightLog.created_at.desc())
        .limit(30)
        .all()
    )
    return ok([
        {"weight_kg": r.weight_kg, "created_at": r.created_at.isoformat() if r.created_at else None}
        for r in rows
    ])


@router.get("/{user_id}/weight-trend")
def weight_trend(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    """每周提醒 + 两周趋势建议；只给建议，不自动改额度。"""
    require_self(user_id, current_user_id)
    user = _get_user(db, user_id)
    plan = compute_target(user)
    now = datetime.utcnow()
    logs = (
        db.query(WeightLog)
        .filter(WeightLog.user_id == user_id)
        .order_by(WeightLog.created_at.asc())
        .all()
    )
    if not logs:
        return ok({
            "status": "no_data",
            "days_since_update": None,
            "latest_weight": user.weight_kg,
            "trend_kg": None,
            "suggestion_kcal": 0,
            "message": "还没有体重记录，先记录一次才能看趋势。",
        })

    latest = logs[-1]
    days_since = max(0, (now - latest.created_at).days) if latest.created_at else None
    if days_since is None:
        status = "ok"
    elif days_since >= 14:
        status = "stale"
    elif days_since >= 7:
        status = "due"
    else:
        status = "ok"

    recent = [l.weight_kg for l in logs if l.created_at and (now - l.created_at).days < 7]
    previous = [
        l.weight_kg for l in logs
        if l.created_at and 7 <= (now - l.created_at).days < 14
    ]
    trend = None
    suggestion = 0
    message = "本周记录正常，保持即可。"
    if status == "stale":
        message = f"距上次更新体重已 {days_since} 天，数据已过期，系统不会自动调整额度。"
    elif status == "due":
        message = f"距上次更新体重 {days_since} 天，建议本周记录一次。"
    elif len(recent) and len(previous):
        trend = round(sum(recent) / len(recent) - sum(previous) / len(previous), 2)
        expected = float(plan.get("weekly_loss_kg") or 0)
        if expected >= 0.2 and trend > -0.2:
            suggestion = -100
            message = "近两周体重基本没变；若饮食执行到位，可考虑每日下调 100 kcal。"
        elif expected >= 0.2 and trend < -expected * 1.5:
            suggestion = 100
            message = "近两周下降偏快，建议每日上调 100 kcal，避免过度节食。"
        elif trend is not None:
            message = f"近两周体重变化 {trend:+.2f}kg，节奏接近目标，暂不调整。"

    return ok({
        "status": status,
        "days_since_update": days_since,
        "latest_weight": latest.weight_kg,
        "recent_avg": round(sum(recent) / len(recent), 2) if recent else None,
        "previous_avg": round(sum(previous) / len(previous), 2) if previous else None,
        "trend_kg": trend,
        "expected_weekly_loss": plan.get("weekly_loss_kg"),
        "suggestion_kcal": suggestion,
        "message": message,
    })
