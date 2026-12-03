import base64
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from agent.workflows.nutrition_agent import extract_json

from ..core import llm_client
from ..core.config import settings
from ..core.database import get_db
from ..core.exercise_presets import (
    EXERCISE_BY_ID,
    EXERCISE_PRESETS,
    burn_for,
    duration_for,
)
from ..core.models import ExerciseLog, MealPlan, TastePreference, User
from ..core.nutrition import compute_target
from ..core.responses import ok
from ..core.schemas import ExerciseLogIn
from ..core.security import get_current_user_id

router = APIRouter(prefix="/api/chat", tags=["多模态对话"])

DEFAULT_TARGET = 1400

DISHES = [
    {"name": "红烧肉", "kcal": 500, "protein": 15, "carbs": 10, "fat": 45},
    {"name": "麻婆豆腐", "kcal": 320, "protein": 18, "carbs": 12, "fat": 22},
    {"name": "清蒸鲈鱼", "kcal": 260, "protein": 32, "carbs": 4, "fat": 13},
    {"name": "番茄炒蛋", "kcal": 240, "protein": 14, "carbs": 10, "fat": 16},
    {"name": "火锅（单人份）", "kcal": 820, "protein": 30, "carbs": 40, "fat": 58},
    {"name": "鸡胸肉沙拉", "kcal": 280, "protein": 30, "carbs": 18, "fat": 9},
]

def _latest_plan(db: Session, user_id: int) -> Optional[MealPlan]:
    return (
        db.query(MealPlan)
        .filter(MealPlan.user_id == user_id)
        .order_by(MealPlan.created_at.desc(), MealPlan.id.desc())
        .first()
    )


def _today_consumed(db: Session, user_id: int) -> tuple[int, int]:
    plan = _latest_plan(db, user_id)
    user = db.get(User, user_id)
    target = compute_target(user)["daily_calories"] if user else DEFAULT_TARGET
    if not plan:
        return 0, target

    days = (plan.plan_data or {}).get("days", [])
    if not days:
        return 0, target

    index = date.today().weekday()
    if index >= len(days):
        index = 0

    total = 0
    for meal in days[index].get("meals", []):
        options = meal.get("options") or []
        if options:
            total += int(options[0].get("calories", 0))

    return total, target


def _pick_dish(text: str) -> Optional[dict]:
    if "火锅" in text:
        return DISHES[4]
    if "鱼" in text:
        return DISHES[2]
    if "沙拉" in text or "轻食" in text:
        return DISHES[5]
    if "豆腐" in text:
        return DISHES[1]
    if "蛋" in text:
        return DISHES[3]
    if any(word in text for word in ("肉", "五花", "红烧")):
        return DISHES[0]
    return None


def _recommend_exercises(knee_injury: bool) -> list[dict]:
    ids = [3, 4, 5] if knee_injury else [1, 2, 3]
    recommendations = []
    for exercise_id in ids:
        preset = EXERCISE_BY_ID[exercise_id]
        recommendations.append(
            {
                **preset,
                "duration": duration_for(preset, preset["base_amount"]),
                "calories_burn": burn_for(preset, preset["base_amount"]),
            }
        )
    return recommendations


async def _llm_advice(
    dish_name: str,
    final_calories: int,
    macros: dict,
    consumed: int,
    target: int,
    is_over: bool,
    note: str,
) -> Optional[str]:
    """用同一个 OpenAI 兼容 Key 生成图片分析建议；无 Key 时返回 None。"""
    system = (
        "你是一位中文临床营养师助理。回答简短、具体、可执行，"
        "不使用恐吓式表达，并提醒异常指标及时就医。"
    )
    user = (
        f"这一餐识别为：{dish_name}，折算热量 {final_calories} kcal，"
        f"蛋白质 {macros['protein']} g、碳水 {macros['carbs']} g、脂肪 {macros['fat']} g。\n"
        f"今日已摄入 {consumed} kcal，目标 {target} kcal，"
        f"{'已超出今日预算' if is_over else '仍在今日预算内'}。\n"
        f"用户补充：{note or '无'}。\n"
        "请用 2-3 句话给出下一口的调整建议；如果超出预算，再给一个温和的活动建议。"
    )
    reply = await llm_client.chat(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.7,
        max_tokens=300,
    )
    return reply.strip() if reply else None


async def _vision_dish(image: UploadFile) -> Optional[dict]:
    """用同一个 Key 的视觉模型识别菜品；未配置或失败时返回 None。"""
    if not settings.VISION_MODEL:
        return None

    content = await image.read()
    if not content or len(content) > settings.UPLOAD_MAX_MB * 1024 * 1024:
        return None

    mime = image.content_type or "image/jpeg"
    if not mime.startswith("image/"):
        return None

    encoded = base64.b64encode(content).decode("ascii")
    prompt = (
        "请识别图片中的主要菜品，并按标准一份估算营养。"
        "只返回 JSON，不要 markdown 或解释，格式："
        '{"dish_name":"菜名","base_calories":500,"protein":15,"carbs":10,"fat":45}。'
        "如果图片不是食物，dish_name 返回空字符串。"
    )
    reply = await llm_client.chat_vision(
        [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{encoded}"},
                    },
                ],
            }
        ]
    )

    data = extract_json(reply or "")
    name = str(data.get("dish_name") or "").strip()
    if not name:
        return None

    def number(key: str, default: int = 0) -> int:
        try:
            value = float(data.get(key, default))
        except (TypeError, ValueError):
            return default
        return max(0, int(round(value)))

    base_calories = min(number("base_calories"), 2000)
    if base_calories <= 0:
        return None

    return {
        "name": name[:40],
        "kcal": base_calories,
        "protein": min(number("protein"), 300),
        "carbs": min(number("carbs"), 500),
        "fat": min(number("fat"), 300),
    }


@router.post("/analyze")
async def analyze(
    image: Optional[UploadFile] = File(default=None),
    text: str = Form(default=""),
    portion_factor: float = Form(default=1.0),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    portion = portion_factor if portion_factor > 0 else 1.0
    portion = min(portion, 3.0)

    dish = await _vision_dish(image) if image is not None else None
    if dish is None:
        dish = _pick_dish(text or "")
    if dish is None:
        # 有图片却识别不出、文本里也没有菜名时，提示用户补充，避免乱猜
        if image is not None:
            raise HTTPException(
                status_code=422,
                detail="图片暂时无法识别，请在输入框补充菜名后重试",
            )
        dish = DISHES[3]

    adjustment = 0
    if any(word in text for word in ("油", "炸", "煎", "辣")):
        adjustment += 40
    if any(word in text for word in ("少油", "清淡", "沙拉")):
        adjustment -= 30

    base_calories = dish["kcal"]
    final_calories = max(50, round(base_calories * portion) + adjustment)
    macros = {
        "protein": round(dish["protein"] * portion),
        "carbs": round(dish["carbs"] * portion),
        "fat": round(dish["fat"] * portion),
    }

    consumed, target = _today_consumed(db, current_user_id)
    remaining = max(0, target - consumed)
    is_over = consumed + final_calories > target

    if is_over:
        fallback_reply = (
            f"这顿{dish['name']}约 {final_calories} kcal，今天只剩 {remaining} kcal "
            "额度啦。别焦虑，选一项运动把额度换回来就好。"
        )
    else:
        fallback_reply = (
            f"这顿{dish['name']}约 {final_calories} kcal，还在今日预算内，继续保持。"
        )

    agent_reply = await _llm_advice(
        dish_name=dish["name"],
        final_calories=final_calories,
        macros=macros,
        consumed=consumed,
        target=target,
        is_over=is_over,
        note=text,
    ) or fallback_reply

    preference = (
        db.query(TastePreference)
        .filter(TastePreference.user_id == current_user_id)
        .first()
    )
    knee_injury = bool(preference.knee_injury) if preference else False

    return ok(
        {
            "recognized_dish": dish["name"],
            "base_calories": base_calories,
            "final_calories": final_calories,
            "macros": macros,
            "is_over_budget": is_over,
            "agent_reply": agent_reply,
            "exercise_recommendations": (
                _recommend_exercises(knee_injury) if is_over else []
            ),
        },
        "分析完成",
    )


@router.get("/exercises")
def list_exercise_presets(
    current_user_id: int = Depends(get_current_user_id),
):
    return ok([dict(preset) for preset in EXERCISE_PRESETS])


@router.post("/exercise-log")
def exercise_log(
    payload: ExerciseLogIn,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id),
):
    preset = EXERCISE_BY_ID.get(payload.exercise_id)
    amount = preset["base_amount"] if preset else 0
    name = payload.name or (preset["name"] if preset else "运动")
    duration = payload.duration or (duration_for(preset, amount) if preset else "")
    burn = (
        payload.calories_burn
        if payload.calories_burn is not None
        else (burn_for(preset, amount) if preset else 0)
    )
    log = ExerciseLog(
        user_id=current_user_id,
        exercise_id=payload.exercise_id,
        name=str(name)[:50],
        duration=str(duration)[:50],
        calories_burn=max(0, min(int(burn), 5000)),
    )
    db.add(log)
    db.commit()
    return ok(None, "打卡成功，已计入今日复盘")
