from typing import Optional

from agent.food_portions import estimate_items

from ..knowledge_base.portion_data import enrich_items, portion_hint_from_items
from .models import HealthReport, MealPlan, TastePreference, User
from .nutrition import compute_target

REPORT_FIELDS = [
    "fasting_glucose",
    "postprandial_glucose",
    "total_cholesterol",
    "triglycerides",
    "hdl_cholesterol",
    "ldl_cholesterol",
    "systolic_bp",
    "diastolic_bp",
    "uric_acid",
    "creatinine",
    "bun",
    "alt",
    "ast",
    "hemoglobin",
]


def user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "gender": user.gender,
        "age": user.age,
        "height_cm": user.height_cm,
        "weight_kg": user.weight_kg,
        "target_weight_kg": user.target_weight_kg,
        "goal_type": user.goal_type,
        "training_intensity": user.training_intensity,
        "activity_level": user.activity_level or "light",
        "target_date": user.target_date,
        "last_weight_update": (
            user.last_weight_update.isoformat() if user.last_weight_update else None
        ),
        "city": user.city,
        "health_goals": user.health_goals or [],
        "bmi": user.bmi,
        "target_plan": compute_target(user),
    }


def report_dict(report: Optional[HealthReport]) -> Optional[dict]:
    if not report:
        return None
    data = {
        "id": report.id,
        "user_id": report.user_id,
        "report_name": report.report_name,
        "notes": report.notes,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }
    data.update({field: getattr(report, field) for field in REPORT_FIELDS})
    return data


def preference_dict(pref: Optional[TastePreference]) -> dict:
    if not pref:
        return {
            "preferred_flavors": [],
            "disliked_foods": [],
            "preferred_cuisines": [],
            "allergies": [],
            "cooking_time_limit": 60,
            "difficulty_preference": "medium",
            "budget_level": "medium",
            "meal_count": 3,
            "knee_injury": False,
        }
    return {
        "preferred_flavors": pref.preferred_flavors or [],
        "disliked_foods": pref.disliked_foods or [],
        "preferred_cuisines": pref.preferred_cuisines or [],
        "allergies": pref.allergies or [],
        "cooking_time_limit": pref.cooking_time_limit,
        "difficulty_preference": pref.difficulty_preference,
        "budget_level": pref.budget_level,
        "meal_count": pref.meal_count,
        "knee_injury": bool(pref.knee_injury),
    }


def plan_summary(plan: MealPlan) -> dict:
    return {
        "id": plan.id,
        "title": plan.title,
        "health_summary": plan.health_summary or {},
        "nutrition_goals": plan.nutrition_goals or {},
        "day_count": len((plan.plan_data or {}).get("days", [])),
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }


def _enrich_days(days: list) -> list:
    """补齐食材明细，并按食材逐项重算 portion_hint。

    旧计划里存的 portion_hint 是按菜名关键词拼出来的（会把燕麦片写成燕麦粥、
    漏掉鸡蛋、米饭与糙米饭重复），这里统一用 items 重算，读接口就能纠正，
    不需要迁移数据库。
    """
    enriched = []
    for day in days:
        meals = []
        for meal in day.get("meals", []):
            options = []
            for option in meal.get("options") or []:
                if option.get("items"):
                    items = option["items"]
                else:
                    calories = int(option.get("calories") or 0)
                    items = estimate_items(option.get("dish_name", ""), calories)
                items = enrich_items(items)
                options.append(
                    {
                        **option,
                        "items": items,
                        "portion_hint": portion_hint_from_items(items),
                    }
                )
            meals.append({**meal, "options": options})
        enriched.append({**day, "meals": meals})
    return enriched


def plan_detail(plan: MealPlan) -> dict:
    data = plan.plan_data or {}
    return {
        "id": plan.id,
        "title": plan.title,
        "health_summary": plan.health_summary or {},
        "nutrition_goals": plan.nutrition_goals or {},
        "days": _enrich_days(data.get("days", [])),
        "shopping_list": plan.shopping_list or [],
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }
