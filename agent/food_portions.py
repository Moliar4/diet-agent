"""按菜名估算食材分量。

大模型生成的食谱不一定带食材明细，旧计划里也没有。这里用菜名关键词 + 常见
食材热量表做确定性补齐，保证每个选项都能显示「XX 克 · XX kcal」，并且
单项热量之和始终等于选项总热量。
"""

from typing import Dict, List, Tuple

# 每 100g 可食部分的热量（kcal），数值为常见估算值。
FOOD_KCAL: Dict[str, float] = {
    "燕麦片": 377,
    "牛奶": 54,
    "鸡蛋": 143,
    "全麦面包": 246,
    "生菜": 15,
    "无糖豆浆": 31,
    "小米粥": 46,
    "菠菜": 24,
    "菜肉包": 220,
    "紫薯": 82,
    "无糖酸奶": 60,
    "混合坚果": 600,
    "面粉": 364,
    "时令蔬菜": 25,
    "玉米": 112,
    "全麦吐司": 250,
    "牛油果": 160,
    "荞麦面": 340,
    "青菜": 15,
    "山药粥": 57,
    "木耳": 27,
    "番茄": 18,
    "牛腩": 283,
    "杂粮米": 350,
    "鸡腿": 150,
    "糙米": 116,
    "鸡胸肉": 165,
    "藜麦": 368,
    "牛肉": 250,
    "大米": 346,
    "豆腐": 76,
    "龙利鱼": 90,
    "菌菇": 28,
    "虾": 99,
    "鲈鱼": 105,
    "西兰花": 34,
    "芦笋": 20,
    "油麦菜": 15,
    "肉丸": 200,
    "冬瓜": 12,
    "三文鱼": 208,
}

# (菜名关键词, [(食材名, 默认克数), ...])
# 长关键词优先匹配；命中的片段会被遮蔽，避免「糙米饭」之后再命中「米饭」。
INGREDIENT_RULES: List[Tuple[str, List[Tuple[str, int]]]] = [
    ("鸡蛋蔬菜饼", [("鸡蛋", 50), ("面粉", 60), ("时令蔬菜", 80)]),
    ("全麦三明治", [("全麦面包", 80), ("鸡蛋", 50), ("生菜", 30)]),
    ("全麦吐司", [("全麦吐司", 70)]),
    ("无糖豆浆", [("无糖豆浆", 250)]),
    ("无糖酸奶", [("无糖酸奶", 150)]),
    ("杂粮饭", [("杂粮米", 100)]),
    ("糙米饭", [("糙米", 100)]),
    ("藜麦饭", [("藜麦", 80)]),
    ("藜麦", [("藜麦", 80)]),
    ("小份米饭", [("大米", 70)]),
    ("小米粥", [("小米粥", 300)]),
    ("山药粥", [("山药粥", 300)]),
    ("水煮蛋", [("鸡蛋", 50)]),
    ("水煮鱼", [("龙利鱼", 180)]),
    ("鸡胸肉", [("鸡胸肉", 150)]),
    ("龙利鱼", [("龙利鱼", 180)]),
    ("三文鱼", [("三文鱼", 120)]),
    ("鲈鱼", [("鲈鱼", 180)]),
    ("虾仁", [("虾", 120)]),
    ("白灼虾", [("虾", 150)]),
    ("牛腩", [("牛腩", 120)]),
    ("牛肉", [("牛肉", 120)]),
    ("鸡腿", [("鸡腿", 120)]),
    ("鸡丁", [("鸡胸肉", 150)]),
    ("滑鸡", [("鸡腿", 120)]),
    ("鸡胸", [("鸡胸肉", 150)]),
    ("菜肉包", [("菜肉包", 120)]),
    ("荞麦面", [("荞麦面", 100)]),
    ("紫薯", [("紫薯", 150)]),
    ("玉米", [("玉米", 200)]),
    ("酸奶", [("无糖酸奶", 150)]),
    ("豆浆", [("无糖豆浆", 250)]),
    ("坚果", [("混合坚果", 15)]),
    ("牛奶", [("牛奶", 250)]),
    ("燕麦", [("燕麦片", 40)]),
    ("牛油果", [("牛油果", 80)]),
    ("番茄", [("番茄", 150)]),
    ("豆腐", [("豆腐", 150)]),
    ("菌菇", [("菌菇", 100)]),
    ("香菇", [("菌菇", 100)]),
    ("木耳", [("木耳", 30)]),
    ("菠菜", [("菠菜", 100)]),
    ("西兰花", [("西兰花", 150)]),
    ("芦笋", [("芦笋", 150)]),
    ("油麦菜", [("油麦菜", 150)]),
    ("青菜", [("青菜", 100)]),
    ("时蔬", [("时令蔬菜", 150)]),
    ("蔬菜", [("时令蔬菜", 150)]),
    ("冬瓜", [("冬瓜", 200)]),
    ("丸子", [("肉丸", 100)]),
    ("米饭", [("大米", 100)]),
    ("鸡蛋", [("鸡蛋", 50)]),
    ("虾", [("虾", 120)]),
    ("沙拉", [("时令蔬菜", 120)]),
]

_SORTED_RULES = sorted(INGREDIENT_RULES, key=lambda rule: len(rule[0]), reverse=True)


def _match_ingredients(dish_name: str) -> List[Tuple[str, int]]:
    """从菜名中匹配食材；每个食材只保留一次。"""
    remaining = dish_name
    picked: List[Tuple[str, int]] = []
    seen = set()

    for keyword, parts in _SORTED_RULES:
        if keyword not in remaining:
            continue
        for ingredient, grams in parts:
            if ingredient in seen:
                continue
            seen.add(ingredient)
            picked.append((ingredient, grams))
        # 遮蔽已命中的片段，避免「糙米饭」继续命中「米饭」。
        remaining = remaining.replace(keyword, "·" * len(keyword))

    return picked


def _single_item(name: str, calories: int) -> List[Dict[str, object]]:
    return [
        {
            "name": name,
            "grams": max(1, int(round(calories / 1.3))),
            "calories": calories,
        }
    ]


def estimate_items(dish_name: str, total_calories: int) -> List[Dict[str, object]]:
    """按菜名拆分食材，并把单项热量缩放到与总热量一致。"""
    name = (dish_name or "").strip() or "食物"
    total = max(1, int(round(total_calories or 0)))

    matched = _match_ingredients(name)
    if not matched or total < len(matched):
        return _single_item(name, total)

    raw_calories = [
        grams * FOOD_KCAL[ingredient] / 100.0 for ingredient, grams in matched
    ]
    raw_total = sum(raw_calories)
    if raw_total <= 0:
        return _single_item(name, total)

    factor = total / raw_total
    calories = [max(1, int(round(value * factor))) for value in raw_calories]
    # 最后一项吸收取整误差，保证求和精确等于总热量。
    calories[-1] = max(1, calories[-1] + total - sum(calories))

    if sum(calories) != total:
        return _single_item(name, total)

    return [
        {
            "name": ingredient,
            "grams": max(1, int(round(grams))),
            "calories": calorie,
        }
        for (ingredient, grams), calorie in zip(matched, calories)
    ]
