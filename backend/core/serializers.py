from typing import Optional

from agent.food_portions import estimate_items

from .models import HealthReport, MealPlan, TastePreference, User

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
        "health_goals": user.health_goals or [],
        "bmi": user.bmi,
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
    """旧计划没有食材明细时按菜名补齐，不写回数据库。"""
    enriched = []
    for day in days:
        meals = []
        for meal in day.get("meals", []):
            options = []
            for option in meal.get("options") or []:
                if option.get("items"):
                    options.append(option)
                    continue
                calories = int(option.get("calories") or 0)
                options.append(
                    {
                        **option,
                        "items": estimate_items(option.get("dish_name", ""), calories),
                    }
                )
            meals.append({**meal, "options": options})
        enriched.append({**day, "meals": meals})
    return enriched


def plan_detail(plan: MealPlan) -> dict:
    data = plan.plan_data or {}
    days = data.get("days", [])
    # 确保每个菜品都包含 portion_hint 字段
    for day in days:
        for meal in day.get("meals", []):
            for option in meal.get("options", []):
                if "portion_hint" not in option:
                    option["portion_hint"] = ""
    return {
        "id": plan.id,
        "title": plan.title,
        "health_summary": plan.health_summary or {},
        "nutrition_goals": plan.nutrition_goals or {},
        "days": _enrich_days(days),
        "shopping_list": plan.shopping_list or [],
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
    }
