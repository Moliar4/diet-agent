"""热量目标计算：减脂 / 维持 / 增肌 / 增重。

四个体重目标共用“当前体重 → 目标体重 + 目标日期”，但热量方向不同：
- 减脂：缺口，受 BMR 下限和缺口上限约束
- 维持：每日摄入 = 每日消耗
- 增肌：小幅盈余，受训练强度和蛋白质上限约束
- 增重：较大盈余，受每周增重上限约束

这里只做纯计算，不碰数据库，方便单测和接口复用。
"""
from datetime import date, datetime, timedelta
import math
from typing import Any, Optional

KG_TO_KCAL = 7700
ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "high": 1.725,
}
ACTIVITY_LABELS = {
    "sedentary": "久坐",
    "light": "轻活动",
    "moderate": "中等活动",
    "high": "高活动",
}
CALORIE_FLOOR = {"male": 1500, "female": 1200}
MAX_DAILY_DEFICIT = 750
MAX_WEEKLY_LOSS_RATE = 0.01

GOAL_LABELS = {
    "lose": "减脂",
    "maintain": "维持体重",
    "gain_muscle": "增肌",
    "gain_weight": "增重",
}
TRAINING_FACTORS = {"low": 1.375, "medium": 1.55, "high": 1.725}
TRAINING_PROTEIN = {"low": 1.6, "medium": 1.8, "high": 2.0}
TRAINING_LABELS = {"low": "低强度", "medium": "中等强度", "high": "高强度"}
# 增肌/增重的每日盈余上限
MUSCLE_SURPLUS_CAP = {"low": 150, "medium": 250, "high": 350}
WEIGHT_GAIN_SURPLUS_CAP = 500


def _is_male(gender: Optional[str]) -> bool:
    return str(gender or "").strip().lower() in ("male", "m", "男")


def _parse_date(value: Any) -> Optional[date]:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _infer_goal(user: Any) -> str:
    goal = str(getattr(user, "goal_type", "") or "").strip()
    if goal in GOAL_LABELS:
        return goal
    weight = float(getattr(user, "weight_kg", 0) or 0)
    target = float(getattr(user, "target_weight_kg", 0) or weight)
    if target < weight - 0.1:
        return "lose"
    if target > weight + 0.1:
        return "gain_weight"
    return "maintain"


def compute_target(user: Any, today: Optional[date] = None) -> dict:
    """返回每日目标与推导过程。"""
    today = today or date.today()
    weight = float(user.weight_kg or 65)
    height = float(user.height_cm or 170)
    age = int(user.age or 30)
    male = _is_male(getattr(user, "gender", None))
    goal = _infer_goal(user)
    intensity = str(getattr(user, "training_intensity", "") or "medium")
    if intensity not in TRAINING_FACTORS:
        intensity = "medium"

    level = str(getattr(user, "activity_level", "") or "light")
    if goal == "gain_muscle":
        factor = TRAINING_FACTORS[intensity]
        activity_label = f"增肌 · {TRAINING_LABELS[intensity]}"
    else:
        factor = ACTIVITY_FACTORS.get(level, ACTIVITY_FACTORS["light"])
        activity_label = ACTIVITY_LABELS.get(level, "轻活动")

    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if male else -161)
    tdee = bmr * factor

    target_weight = float(getattr(user, "target_weight_kg", None) or weight)
    goal_date = _parse_date(getattr(user, "target_date", None))
    if goal_date is None:
        goal_date = today + timedelta(weeks=12)
    days_left = max(1, (goal_date - today).days)
    diff = target_weight - weight  # 正数=增重，负数=减脂

    deficit = 0.0
    surplus = 0.0
    required = 0.0
    cap = 0.0
    floor_applied = False
    capped = False
    mismatch = False

    if goal == "lose":
        if diff < 0:
            required = abs(diff) * KG_TO_KCAL / days_left
            max_by_rate = MAX_WEEKLY_LOSS_RATE * weight * KG_TO_KCAL / 7
            cap = min(MAX_DAILY_DEFICIT, max_by_rate)
            deficit = min(required, cap)
        else:
            mismatch = True

        floor = max(CALORIE_FLOOR["male" if male else "female"], bmr)
        floor_rounded = int(math.ceil(floor / 50) * 50)
        raw_intake = tdee - deficit
        floor_applied = raw_intake < floor
        intake = max(floor, raw_intake)
        daily_calories = max(floor_rounded, int(round(intake / 50) * 50))
        deficit = max(0.0, tdee - daily_calories)
        capped = required > deficit + 1

    elif goal == "maintain":
        daily_calories = int(round(tdee / 50) * 50)
        deficit = 0.0
        surplus = 0.0

    elif goal == "gain_muscle":
        if diff > 0:
            required = diff * KG_TO_KCAL / days_left
            cap = MUSCLE_SURPLUS_CAP[intensity]
            surplus = min(required, cap)
        elif diff < 0:
            mismatch = True
        daily_calories = int(round((tdee + surplus) / 50) * 50)
        surplus = max(0.0, daily_calories - tdee)
        deficit = 0.0
        capped = required > surplus + 1

    else:  # gain_weight
        if diff > 0:
            required = diff * KG_TO_KCAL / days_left
            cap = WEIGHT_GAIN_SURPLUS_CAP
            surplus = min(required, cap)
        elif diff < 0:
            mismatch = True
        daily_calories = int(round((tdee + surplus) / 50) * 50)
        surplus = max(0.0, daily_calories - tdee)
        deficit = 0.0
        capped = required > surplus + 1

    if goal == "gain_muscle":
        protein = round(weight * TRAINING_PROTEIN[intensity])
    elif goal == "gain_weight":
        protein = round(weight * 1.6)
    else:
        protein = round(weight * 1.3)
    protein = min(protein, round(weight * 2.2))

    fat = round(daily_calories * 0.25 / 9)
    carbs = max(50, round((daily_calories - protein * 4 - fat * 9) / 4))

    weekly_change = (surplus - deficit) * 7 / KG_TO_KCAL
    days_needed = None
    if abs(diff) > 0.1 and abs(weekly_change) > 1e-6:
        days_needed = abs(diff) * KG_TO_KCAL / abs(surplus - deficit)
    projected_date = today + timedelta(days=days_needed) if days_needed else today

    return {
        "goal_type": goal,
        "goal_label": GOAL_LABELS[goal],
        "training_intensity": intensity if goal == "gain_muscle" else None,
        "training_label": TRAINING_LABELS[intensity] if goal == "gain_muscle" else None,
        "daily_calories": int(daily_calories),
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,
        "bmr": round(bmr),
        "tdee": round(tdee),
        "activity_level": level,
        "activity_label": activity_label,
        "activity_factor": round(factor, 3),
        "required_deficit": round(required) if goal == "lose" else 0,
        "deficit": round(deficit),
        "deficit_cap": round(cap) if goal == "lose" else 0,
        "required_surplus": round(required) if goal.startswith("gain") else 0,
        "surplus": round(surplus),
        "surplus_cap": round(cap) if goal.startswith("gain") else 0,
        "weekly_change_kg": round(weekly_change, 2),
        "weekly_loss_kg": round(max(0.0, -weekly_change), 2),
        "projected_date": projected_date.isoformat() if projected_date else None,
        "target_date": goal_date.isoformat(),
        "days_left": days_left,
        "floor_applied": floor_applied,
        "capped": capped,
        "goal_mismatch": mismatch,
        "reached": abs(diff) <= 0.1,
    }
