from typing import Any, Optional

from agent.food_portions import estimate_items

from ..knowledge_base.portion_data import enrich_items, portion_hint_from_items
from ..knowledge_base.dish_db import DISHES
from .rag_engine import detect_issues

WEEK_DAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

BREAKFASTS = [
    {"dish_name": "燕麦牛奶 + 水煮蛋", "calories": 320, "protein": 18, "carbs": 42, "fat": 9, "tags": ["低GI"]},
    {"dish_name": "全麦三明治 + 无糖豆浆", "calories": 310, "protein": 16, "carbs": 44, "fat": 8, "tags": ["低GI"]},
    {"dish_name": "小米粥 + 水煮蛋 + 凉拌菠菜", "calories": 300, "protein": 17, "carbs": 38, "fat": 9, "tags": ["低盐"]},
    {"dish_name": "菜肉包 + 无糖豆浆", "calories": 360, "protein": 16, "carbs": 50, "fat": 10, "tags": []},
    {"dish_name": "紫薯 + 无糖酸奶 + 坚果", "calories": 330, "protein": 14, "carbs": 45, "fat": 11, "tags": ["低GI"]},
    {"dish_name": "鸡蛋蔬菜饼 + 牛奶", "calories": 340, "protein": 18, "carbs": 36, "fat": 13, "tags": ["低盐"]},
    {"dish_name": "玉米 + 鸡蛋 + 豆浆", "calories": 310, "protein": 17, "carbs": 40, "fat": 9, "tags": ["低GI"]},
    {"dish_name": "全麦吐司 + 牛油果鸡蛋", "calories": 350, "protein": 16, "carbs": 34, "fat": 16, "tags": ["低GI"]},
    {"dish_name": "荞麦面 + 青菜 + 鸡蛋", "calories": 360, "protein": 19, "carbs": 48, "fat": 10, "tags": ["低GI"]},
    {"dish_name": "山药粥 + 鸡蛋 + 凉拌木耳", "calories": 300, "protein": 15, "carbs": 42, "fat": 8, "tags": ["低GI"]},
]

LUNCHES = [
    {"dish_name": "番茄牛腩 + 杂粮饭", "calories": 560, "protein": 34, "carbs": 62, "fat": 16, "tags": []},
    {"dish_name": "清蒸鸡腿 + 糙米饭", "calories": 520, "protein": 38, "carbs": 55, "fat": 14, "tags": ["低盐"]},
    {"dish_name": "宫保鸡丁（少油）+ 藜麦饭", "calories": 540, "protein": 32, "carbs": 58, "fat": 18, "tags": []},
    {"dish_name": "小炒黄牛肉 + 米饭", "calories": 580, "protein": 36, "carbs": 64, "fat": 18, "tags": []},
    {"dish_name": "少油麻婆豆腐 + 杂粮饭", "calories": 450, "protein": 24, "carbs": 52, "fat": 16, "tags": ["低盐"]},
    {"dish_name": "川味水煮鱼（少油版）+ 杂粮饭", "calories": 610, "protein": 42, "carbs": 52, "fat": 22, "tags": ["高嘌呤"]},
    {"dish_name": "香菇滑鸡 + 糙米饭", "calories": 530, "protein": 36, "carbs": 58, "fat": 14, "tags": ["低盐"]},
    {"dish_name": "番茄龙利鱼 + 米饭", "calories": 500, "protein": 34, "carbs": 58, "fat": 13, "tags": ["低盐", "高嘌呤"]},
    {"dish_name": "虾仁豆腐 + 藜麦饭", "calories": 480, "protein": 30, "carbs": 50, "fat": 16, "tags": ["低盐", "高嘌呤"]},
    {"dish_name": "牛肉蔬菜卷 + 杂粮饭", "calories": 540, "protein": 34, "carbs": 54, "fat": 18, "tags": []},
    {"dish_name": "清蒸鲈鱼 + 糙米饭", "calories": 490, "protein": 36, "carbs": 52, "fat": 13, "tags": ["低盐", "高嘌呤"]},
    {"dish_name": "蒜蓉虾仁 + 荞麦面", "calories": 500, "protein": 32, "carbs": 56, "fat": 14, "tags": ["高嘌呤"]},
]

DINNERS = [
    {"dish_name": "清蒸鲈鱼 + 西兰花", "calories": 380, "protein": 38, "carbs": 24, "fat": 13, "tags": ["低盐", "高嘌呤"]},
    {"dish_name": "蒜蓉虾仁 + 芦笋", "calories": 420, "protein": 36, "carbs": 20, "fat": 18, "tags": ["高嘌呤"]},
    {"dish_name": "豆腐菌菇汤 + 凉拌菠菜", "calories": 350, "protein": 22, "carbs": 30, "fat": 14, "tags": ["低盐"]},
    {"dish_name": "番茄龙利鱼 + 油麦菜", "calories": 400, "protein": 34, "carbs": 26, "fat": 16, "tags": ["高嘌呤"]},
    {"dish_name": "白灼虾 + 西兰花", "calories": 390, "protein": 38, "carbs": 24, "fat": 14, "tags": ["高嘌呤"]},
    {"dish_name": "鸡胸肉沙拉", "calories": 280, "protein": 30, "carbs": 18, "fat": 9, "tags": ["低GI"]},
    {"dish_name": "香煎鸡胸 + 时蔬", "calories": 420, "protein": 38, "carbs": 22, "fat": 18, "tags": ["低盐"]},
    {"dish_name": "冬瓜丸子汤 + 杂粮饭", "calories": 430, "protein": 26, "carbs": 48, "fat": 12, "tags": ["低盐"]},
    {"dish_name": "香菇豆腐煲 + 青菜", "calories": 360, "protein": 24, "carbs": 32, "fat": 14, "tags": ["低盐"]},
    {"dish_name": "牛肉炒时蔬 + 小份米饭", "calories": 460, "protein": 32, "carbs": 42, "fat": 18, "tags": []},
    {"dish_name": "鸡蛋羹 + 杂粮饭 + 炒青菜", "calories": 380, "protein": 20, "carbs": 46, "fat": 11, "tags": ["低盐"]},
    {"dish_name": "三文鱼藜麦沙拉", "calories": 440, "protein": 32, "carbs": 32, "fat": 20, "tags": ["高嘌呤"]},
]

# 结构化菜品库（8 大菜系 × 20 道 + 东北/西北/家常 + 12 早餐）覆盖上面的旧池子
BREAKFASTS = [d for d in DISHES if d["meal_type"] == "早餐"]
LUNCHES = [d for d in DISHES if d["meal_type"] == "午餐"]
DINNERS = [d for d in DISHES if d["meal_type"] == "晚餐"]


def _filter_pool(
    pool: list[dict],
    preferences: Any,
    issues: list[str],
    use_cuisine: bool = True,
) -> tuple[list[dict], str]:
    allergies = list(getattr(preferences, "allergies", None) or []) if preferences else []
    disliked = list(getattr(preferences, "disliked_foods", None) or []) if preferences else []
    avoided = [item for item in allergies + disliked if item]

    filtered = []
    for dish in pool:
        name = dish["dish_name"]
        if any(item in name for item in avoided):
            continue
        if "高尿酸" in issues and "高嘌呤" in dish["tags"]:
            continue
        filtered.append(dish)

    warning = ""
    if len(filtered) < 3:
        warning = "当前忌口/过敏条件下可选菜品不足，部分餐次会重复；可放宽一条忌口后重新生成。"

    # 菜系偏好：优先保留选中菜系；不足 6 道时再补充其它菜系，避免一周重复
    selected = []
    if use_cuisine and preferences:
        selected = [
            c for c in (getattr(preferences, "preferred_cuisines", None) or []) if c
        ]
    if selected:
        preferred = [dish for dish in filtered if dish.get("cuisine") in selected]
        if len(preferred) >= 3:
            filtered = preferred
        elif preferred:
            rest = [dish for dish in filtered if dish not in preferred]
            filtered = preferred + rest
        else:
            warning = f"所选菜系（{'、'.join(selected)}）暂未收录，已按其他菜系生成。"
    if len(filtered) < 3 and not warning:
        warning = "当前条件下可选菜品不足，部分餐次会重复；可放宽一条忌口后重新生成。"

    if "高血糖" in issues or "餐后血糖偏高" in issues:
        filtered.sort(key=lambda item: "低GI" not in item["tags"])
    if "高血压" in issues:
        filtered.sort(key=lambda item: "低盐" not in item["tags"])
    return filtered, warning


def _pick(pool: list[dict], start: int, count: int = 3) -> list[dict]:
    picked = []
    for offset in range(count):
        dish = pool[(start + offset) % len(pool)]
        items = enrich_items(estimate_items(dish["dish_name"], dish["calories"]))
        picked.append(
            {
                "dish_name": dish["dish_name"],
                "calories": dish["calories"],
                "protein": dish["protein"],
                "carbs": dish["carbs"],
                "fat": dish["fat"],
                "tags": dish["tags"],
                # 具象化分量描述：按 items 逐项生成，和食材明细一一对应
                "portion_hint": portion_hint_from_items(items),
                # 食材明细（克重估算，供食谱详情页展示）
                "items": items,
            }
        )
    return picked


def _nutrition_goals(user: Any) -> dict:
    from .nutrition import compute_target

    result = compute_target(user)
    return {
        "daily_calories": result["daily_calories"],
        "protein_g": result["protein_g"],
        "carbs_g": result["carbs_g"],
        "fat_g": result["fat_g"],
        "target_plan": result,
    }


INGREDIENT_RULES = [
    ("鸡胸", "鸡胸肉", "蛋白质"),
    ("鸡腿", "鸡腿", "蛋白质"),
    ("牛腩", "牛腩", "蛋白质"),
    ("牛肉", "牛肉", "蛋白质"),
    ("龙利鱼", "龙利鱼", "蛋白质"),
    ("三文鱼", "三文鱼", "蛋白质"),
    ("鲈鱼", "鲈鱼", "蛋白质"),
    ("虾", "虾", "蛋白质"),
    ("鸡蛋", "鸡蛋", "蛋白质"),
    ("豆腐", "豆腐", "蛋白质"),
    ("豆浆", "无糖豆浆", "蛋白质"),
    ("牛奶", "牛奶", "蛋白质"),
    ("酸奶", "无糖酸奶", "蛋白质"),
    ("丸子", "肉丸", "蛋白质"),
    ("燕麦", "燕麦片", "主食"),
    ("全麦", "全麦面包", "主食"),
    ("小米", "小米", "主食"),
    ("紫薯", "紫薯", "主食"),
    ("玉米", "玉米", "主食"),
    ("荞麦面", "荞麦面", "主食"),
    ("荞麦", "荞麦", "主食"),
    ("藜麦", "藜麦", "主食"),
    ("糙米", "糙米", "主食"),
    ("杂粮饭", "杂粮米", "主食"),
    ("山药", "山药", "主食"),
    ("米饭", "大米", "主食"),
    ("吐司", "全麦吐司", "主食"),
    ("三明治", "全麦面包", "主食"),
    ("菜肉包", "菜肉包", "主食"),
    ("西兰花", "西兰花", "蔬菜"),
    ("菠菜", "菠菜", "蔬菜"),
    ("芦笋", "芦笋", "蔬菜"),
    ("油麦菜", "油麦菜", "蔬菜"),
    ("青菜", "青菜", "蔬菜"),
    ("时蔬", "时令蔬菜", "蔬菜"),
    ("菌菇", "菌菇", "蔬菜"),
    ("木耳", "木耳", "蔬菜"),
    ("冬瓜", "冬瓜", "蔬菜"),
    ("番茄", "番茄", "蔬菜"),
    ("牛油果", "牛油果", "蔬菜"),
    ("坚果", "混合坚果", "其他"),
]

CATEGORY_ORDER = ["主食", "蛋白质", "蔬菜", "其他"]


def build_shopping_list(days: list[dict]) -> list[dict]:
    """无大模型时，从食谱菜名中提取高频食材，生成规则版购物清单。"""
    counted: dict[str, dict] = {}
    for day in days:
        for meal in day.get("meals", []):
            options = meal.get("options") or []
            if not options:
                continue
            name = options[0].get("dish_name", "")
            seen = set()
            for keyword, ingredient, category in INGREDIENT_RULES:
                if keyword in name and ingredient not in seen:
                    seen.add(ingredient)
                    item = counted.setdefault(
                        ingredient, {"category": category, "count": 0}
                    )
                    item["count"] += 1

    grouped: dict[str, list[dict]] = {}
    for ingredient, info in counted.items():
        grouped.setdefault(info["category"], []).append(
            {"name": ingredient, "amount": f"约 {info['count']} 份"}
        )

    return [
        {"category": category, "items": grouped[category]}
        for category in CATEGORY_ORDER
        if grouped.get(category)
    ]


def _health_summary(report: Any, issues: list[str]) -> dict:
    if not report:
        return {
            "issues": [],
            "summary": "尚未录入体检报告，按通用健康饮食原则生成。",
        }
    if not issues:
        return {
            "issues": [],
            "summary": "最近一次体检未发现明显异常，按均衡饮食原则生成。",
        }
    return {
        "issues": issues,
        "summary": "结合最近一次体检，已规避相关风险食物，并在同类菜品中优先低盐 / 低 GI 选项。",
    }


def generate_plan(
    user: Any,
    report: Any,
    preferences: Any,
    plan_name: Optional[str] = None,
) -> dict:
    issues = detect_issues(report)
    breakfasts, bw = _filter_pool(BREAKFASTS, preferences, issues, use_cuisine=False)
    lunches, lw = _filter_pool(LUNCHES, preferences, issues)
    dinners, dw = _filter_pool(DINNERS, preferences, issues)
    warnings = [w for w in (bw, lw, dw) if w]
    if not breakfasts or not lunches or not dinners:
        raise ValueError("当前忌口/过敏条件下没有可选菜品，请放宽至少一条忌口后重试。")

    days = []
    for day_index, day_name in enumerate(WEEK_DAYS):
        meals = [
            {
                "meal_type": "早餐",
                "options": _pick(breakfasts, day_index * 2),
            },
            {
                "meal_type": "午餐",
                "options": _pick(lunches, day_index * 2 + 1),
            },
            {
                "meal_type": "晚餐",
                "options": _pick(dinners, day_index * 2 + 2),
            },
        ]
        days.append({"day": day_name, "meals": meals})

    health = _health_summary(report, issues)
    if warnings:
        health["warnings"] = warnings

    return {
        "title": plan_name or "AI 智能周食谱",
        "health_summary": health,
        "nutrition_goals": _nutrition_goals(user),
        "days": days,
        "shopping_list": build_shopping_list(days),
    }


def flatten_plan(plan_data: dict, nutrition_goals: dict) -> dict:
    """转换成现有概览 / 对话页使用的一份三餐结构。"""
    days = []
    for day in plan_data.get("days", []):
        meals = []
        for meal in day.get("meals", []):
            options = meal.get("options") or []
            if not options:
                continue
            first = options[0]
            items = enrich_items(
                first.get("items")
                or estimate_items(first["dish_name"], first["calories"])
            )
            meals.append(
                {
                    "meal_type": meal["meal_type"],
                    "dish_name": first["dish_name"],
                    "calories": first["calories"],
                    "protein": first["protein"],
                    "carbs": first["carbs"],
                    "fat": first["fat"],
                    # 旧计划里存下来的提示可能是按菜名猜的，这里统一按 items 重算
                    "portion_hint": portion_hint_from_items(items),
                    "items": items,
                }
            )
        days.append({"day": day["day"], "meals": meals})

    return {
        "plan_id": plan_data.get("plan_id"),
        "week_start": plan_data.get("week_start"),
        "summary": plan_data.get("summary", ""),
        "target_calories": nutrition_goals.get("daily_calories", 1400),
        "days": days,
    }
