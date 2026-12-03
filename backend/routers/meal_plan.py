from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core import agent_service
from ..core.database import get_db
from ..core.models import HealthReport, MealPlan, TastePreference, User
from ..core.plan_generator import flatten_plan, generate_plan
from ..core.responses import ok
from ..core.schemas import MealPlanGenerateIn
from ..core.security import get_current_user_id, require_self
from ..core.serializers import plan_detail, plan_summary

router = APIRouter(prefix="/api/meal-plans", tags=["智能食谱"])
legacy_router = APIRouter(prefix="/api/plan", tags=["智能食谱-兼容"])


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user


def _latest_report(db: Session, user_id: int) -> Optional[HealthReport]:
    return (
        db.query(HealthReport)
        .filter(HealthReport.user_id == user_id)
        .order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
        .first()
    )


def _preference(db: Session, user_id: int) -> Optional[TastePreference]:
    return (
        db.query(TastePreference)
        .filter(TastePreference.user_id == user_id)
        .first()
    )


def _monday_of_week() -> str:
    today = date.today()
    return (today - timedelta(days=today.weekday())).isoformat()


async def _create_plan(
    db: Session, user_id: int, plan_name: Optional[str] = None
) -> MealPlan:
    user = _get_user(db, user_id)
    report = _latest_report(db, user_id)
    pref = _preference(db, user_id)

    # Agent 工作流：有 LLM Key 时由大模型生成，否则自动使用内置周食谱
    result = await agent_service.generate_meal_plan(user, report, pref, plan_name)
    data = result.get("plan") or {}
    if not data.get("days"):
        data = generate_plan(user, report, pref, plan_name)

    plan = MealPlan(
        user_id=user_id,
        title=data["title"],
        health_summary=data["health_summary"],
        nutrition_goals=data["nutrition_goals"],
        plan_data={"days": data["days"]},
        shopping_list=data.get("shopping_list") or [],
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def _legacy_payload(plan: MealPlan) -> dict:
    payload = flatten_plan(plan.plan_data or {}, plan.nutrition_goals or {})
    payload["plan_id"] = plan.id
    payload["week_start"] = _monday_of_week()
    payload["summary"] = (plan.health_summary or {}).get("summary", "")
    payload["warnings"] = (plan.health_summary or {}).get("warnings", [])
    payload["target_calories"] = (plan.nutrition_goals or {}).get(
        "daily_calories", 1400
    )
    return payload


@router.post("/generate/{user_id}")
async def generate_for_user(
    user_id: int,
    payload: Optional[MealPlanGenerateIn] = None,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    try:
        plan = await _create_plan(db, user_id, payload.plan_name if payload else None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ok(plan_detail(plan), "食谱生成成功")


@router.get("/{user_id}")
def list_plans(
    user_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    require_self(user_id, current_user_id)
    plans = (
        db.query(MealPlan)
        .filter(MealPlan.user_id == user_id)
        .order_by(MealPlan.created_at.desc(), MealPlan.id.desc())
        .all()
    )
    return ok([plan_summary(plan) for plan in plans])


@router.get("/detail/{plan_id}")
def get_plan_detail(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    plan = db.get(MealPlan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="食谱不存在")
    require_self(plan.user_id, current_user_id)
    return ok(plan_detail(plan))


@router.delete("/detail/{plan_id}")
def delete_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    plan = db.get(MealPlan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="食谱不存在")
    require_self(plan.user_id, current_user_id)
    db.delete(plan)
    db.commit()
    return ok(None, "食谱已删除")


@legacy_router.post("/generate")
async def generate_plan_legacy(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    try:
        plan = await _create_plan(db, current_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ok(_legacy_payload(plan), "计划生成成功")


@legacy_router.get("/latest")
async def latest_plan_legacy(
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    plan = (
        db.query(MealPlan)
        .filter(MealPlan.user_id == current_user_id)
        .order_by(MealPlan.created_at.desc(), MealPlan.id.desc())
        .first()
    )
    if not plan:
        # 不在 GET 里同步触发生成：LLM 生成一整周食谱可能耗时 1 分钟以上，
        # 会把这个 GET 卡死，前端整页 loading 假死。返回空数据，
        # 由前端展示空状态并引导用户显式调用 POST /api/plan/generate。
        return ok(None)
    return ok(_legacy_payload(plan))
