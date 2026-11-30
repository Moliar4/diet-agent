"""具象化分量映射与卡路里计算工具。

核心能力：
1. 根据食物名称查询对应的视觉单位、克重和卡路里
2. 根据视觉单位系数（如"半拳"、"两掌心"）计算实际克重和卡路里
3. 为菜品生成具象化描述（从菜名中提取食材并匹配视觉单位）
"""

import re
from typing import Optional

from sqlalchemy.orm import Session

from .models import FoodPortion

# ---- 菜名食材提取规则 ----
# 将菜名中的食材关键词映射到 food_portions 表中的 food_name
DISH_INGREDIENT_RULES: list[tuple[str, str]] = [
    # 主食
    ("米饭", "米饭"),
    ("糙米饭", "糙米饭"),
    ("杂粮饭", "杂粮饭"),
    ("藜麦饭", "藜麦饭"),
    ("荞麦面", "荞麦面"),
    ("面条", "面条"),
    ("燕麦", "燕麦片"),
    ("全麦面包", "全麦面包"),
    ("全麦吐司", "全麦面包"),
    ("三明治", "全麦面包"),
    ("玉米", "玉米"),
    ("紫薯", "紫薯"),
    ("山药", "紫薯"),  # 份量相近，复用
    # 蛋白质
    ("鸡胸", "鸡胸肉"),
    ("鸡腿", "鸡胸肉"),
    ("牛肉", "瘦肉"),
    ("牛腩", "牛腩"),
    ("龙利鱼", "鱼肉"),
    ("鲈鱼", "鱼肉"),
    ("三文鱼", "鱼肉"),
    ("水煮鱼", "鱼肉"),
    ("虾仁", "虾"),
    ("白灼虾", "虾"),
    ("鸡蛋", "鸡蛋"),
    ("鸡蛋羹", "鸡蛋"),
    ("豆腐", "豆腐"),
    ("麻婆豆腐", "豆腐"),
    ("牛奶", "牛奶"),
    ("豆浆", "无糖豆浆"),
    ("酸奶", "无糖酸奶"),
    # 蔬菜
    ("西兰花", "西兰花"),
    ("菠菜", "菠菜"),
    ("番茄", "番茄"),
    ("菌菇", "菌菇"),
    ("香菇", "菌菇"),
    ("木耳", "菌菇"),
    ("青菜", "绿叶蔬菜"),
    ("时蔬", "绿叶蔬菜"),
    ("油麦菜", "绿叶蔬菜"),
    ("芦笋", "绿叶蔬菜"),
    # 水果
    ("苹果", "苹果"),
    ("蓝莓", "蓝莓"),
    ("香蕉", "香蕉"),
    # 其他
    ("坚果", "坚果"),
    ("牛油果", "牛油果"),
]

# 视觉单位系数（支持"半拳""两掌心"等复合描述）
UNIT_COEFFICIENTS = [
    (r"半", 0.5),
    (r"三分之一|1/3", 1 / 3),
    (r"四分之一|1/4", 0.25),
    (r"两|2", 2.0),
    (r"三|3", 3.0),
    (r"小份", 0.7),
    (r"大份", 1.5),
    (r"双倍", 2.0),
]


def get_portion_by_food(db: Session, food_name: str) -> Optional[FoodPortion]:
    """根据食物名查询视觉单位映射。"""
    return (
        db.query(FoodPortion)
        .filter(FoodPortion.food_name == food_name)
        .first()
    )


def get_all_portions(db: Session, category: Optional[str] = None) -> list[FoodPortion]:
    """查询全部分量映射，可按分类筛选。"""
    query = db.query(FoodPortion)
    if category:
        query = query.filter(FoodPortion.category == category)
    return query.order_by(FoodPortion.category, FoodPortion.food_name).all()


def calculate_portion(
    food_name: str,
    coefficient: float = 1.0,
    db: Session = None,
) -> Optional[dict]:
    """根据食物名和系数计算实际克重和卡路里。

    参数:
        food_name:   食物名称（如"米饭"）
        coefficient: 系数（1.0 = 一标准单位，0.5 = 半份，2.0 = 两份）
        db:          数据库会话

    返回:
        {
            "food_name": "米饭",
            "visual_description": "一拳头大小的米饭",
            "coefficient": 0.5,
            "adjusted_description": "半拳头大小的米饭",
            "gram_weight": 75,
            "calories": 87,
            "protein": 1.9,
            "carbs": 18.75,
            "fat": 0.25,
        }
    """
    if db is None or coefficient <= 0:
        return None

    portion = get_portion_by_food(db, food_name)
    if not portion:
        return None

    # 根据系数调整描述前缀
    if coefficient == 0.5:
        prefix = "半"
    elif coefficient == 1 / 3:
        prefix = "三分之一"
    elif coefficient == 0.25:
        prefix = "四分之一"
    elif coefficient == 2.0:
        prefix = "两"
    elif coefficient < 1:
        prefix = f"{int(coefficient * 10) / 10}"
    elif coefficient > 1:
        prefix = str(int(coefficient)) if coefficient == int(coefficient) else f"{coefficient:.1f}"
    else:
        prefix = "一"

    adjusted_label = portion.unit_label
    if coefficient != 1.0:
        # 把"一拳头"替换为"半拳头"或"两拳头"
        adjusted_label = re.sub(r"^一", prefix, portion.unit_label)
        if not adjusted_label.startswith(prefix):
            adjusted_label = prefix + portion.unit_label[1:]

    return {
        "food_name": portion.food_name,
        "visual_description": portion.unit_label,
        "coefficient": coefficient,
        "adjusted_description": adjusted_label,
        "gram_weight": round(portion.gram_weight * coefficient, 1),
        "calories": round(portion.calories * coefficient, 1),
        "protein": round(portion.protein * coefficient, 1) if portion.protein else None,
        "carbs": round(portion.carbs * coefficient, 1) if portion.carbs else None,
        "fat": round(portion.fat * coefficient, 1) if portion.fat else None,
        "icon": portion.icon,
    }


def generate_dish_portions(
    dish_name: str,
    db: Session = None,
) -> list[dict]:
    """从菜名中提取食材，并生成具象化分量描述。

    例如菜名 "番茄牛腩 + 杂粮饭" 会返回:
    [
        {"ingredient": "番茄", "visual_description": "一拳头大小的番茄", ...},
        {"ingredient": "牛腩", "visual_description": "一个掌心大小的牛腩", ...},
        {"ingredient": "杂粮饭", "visual_description": "一拳头大小的杂粮饭", ...},
    ]
    """
    if db is None:
        return []

    # 去掉菜名中的做法修饰词
    clean_name = re.sub(r"[（(].*?[)）]", "", dish_name)
    clean_name = re.sub(r"(少油|少盐|清淡|蒸|煮|炖|炒|煎|凉拌|白灼|清蒸|香煎|蒜蓉)", " ", clean_name)

    portions = []
    seen = set()
    for keyword, food_name in DISH_INGREDIENT_RULES:
        if keyword in clean_name and food_name not in seen:
            seen.add(food_name)
            calc = calculate_portion(food_name, 1.0, db)
            if calc:
                portions.append({
                    "ingredient": food_name,
                    **calc,
                })

    return portions


def parse_visual_coefficient(text: str) -> float:
    """从文本中解析视觉单位系数。

    例如 "半拳米饭" -> 0.5, "两掌心鸡胸肉" -> 2.0, "一拳头" -> 1.0
    """
    if not text:
        return 1.0
    for pattern, coeff in UNIT_COEFFICIENTS:
        if re.search(pattern, text):
            return coeff
    return 1.0
