"""具象化分量映射库种子数据。

定义常见食物的「视觉单位」与克重、卡路里的对应关系。
用户无需电子秤，用「一拳头米饭」「一个掌心瘦肉」「一捧蔬菜」等视觉量词即可估算份量。

数据来源参考：《中国居民膳食指南（2022）》常用食物重量折算表 + 通用营养密度估算。
"""

from typing import Any, Dict, List, Optional

FOOD_PORTIONS = [
    # ---- 主食类 ----
    {
        "food_name": "米饭",
        "visual_unit": "拳头",
        "unit_label": "一拳头大小的米饭",
        "gram_weight": 150,
        "calories": 174,
        "protein": 3.9,
        "carbs": 38.8,
        "fat": 0.4,
        "category": "主食",
        "icon": "rice",
    },
    {
        "food_name": "糙米饭",
        "visual_unit": "碗",
        "unit_label": "一小碗糙米饭",
        "gram_weight": 150,
        "calories": 165,
        "protein": 4.5,
        "carbs": 34.5,
        "fat": 1.2,
        "category": "主食",
        "icon": "rice",
    },
    {
        "food_name": "杂粮饭",
        "visual_unit": "拳头",
        "unit_label": "一拳头大小的杂粮饭",
        "gram_weight": 150,
        "calories": 180,
        "protein": 5.1,
        "carbs": 38.2,
        "fat": 0.9,
        "category": "主食",
        "icon": "rice",
    },
    {
        "food_name": "面条",
        "visual_unit": "碗",
        "unit_label": "一碗熟面条",
        "gram_weight": 180,
        "calories": 250,
        "protein": 7.2,
        "carbs": 50.4,
        "fat": 1.1,
        "category": "主食",
        "icon": "noodle",
    },
    {
        # 这里是干燕麦片（食谱 items 里的 40g 指的是干重），不是燕麦粥。
        # 原来写成「一拳头大小的燕麦粥 / 200g」，导致 40g 燕麦片被描述成半拳燕麦粥。
        "food_name": "燕麦片",
        "visual_unit": "把",
        "unit_label": "一小把燕麦片",
        "gram_weight": 40,
        "calories": 150.8,
        "protein": 6,
        "carbs": 24.4,
        "fat": 2.7,
        "category": "主食",
        "icon": "oat",
    },
    {
        "food_name": "全麦面包",
        "visual_unit": "片",
        "unit_label": "一片全麦面包",
        "gram_weight": 35,
        "calories": 86.1,
        "protein": 3.1,
        "carbs": 15.7,
        "fat": 1.2,
        "category": "主食",
        "icon": "bread",
    },
    {
        "food_name": "玉米",
        "visual_unit": "根",
        "unit_label": "一根中等大小的玉米",
        "gram_weight": 200,
        "calories": 170,
        "protein": 5.0,
        "carbs": 38.0,
        "fat": 1.2,
        "category": "主食",
        "icon": "corn",
    },
    {
        "food_name": "紫薯",
        "visual_unit": "个",
        "unit_label": "一个紫薯",
        "gram_weight": 130,
        "calories": 130,
        "protein": 2.6,
        "carbs": 30.0,
        "fat": 0.3,
        "category": "主食",
        "icon": "sweet_potato",
    },
    {
        "food_name": "藜麦饭",
        "visual_unit": "碗",
        "unit_label": "一小碗藜麦饭",
        "gram_weight": 150,
        "calories": 180,
        "protein": 6.6,
        "carbs": 30.0,
        "fat": 2.4,
        "category": "主食",
        "icon": "rice",
    },
    {
        "food_name": "荞麦面",
        "visual_unit": "碗",
        "unit_label": "一碗荞麦面",
        "gram_weight": 180,
        "calories": 235,
        "protein": 8.1,
        "carbs": 48.6,
        "fat": 1.3,
        "category": "主食",
        "icon": "noodle",
    },

    # ---- 蛋白质类 ----
    {
        "food_name": "鸡胸肉",
        "visual_unit": "掌心",
        "unit_label": "一掌心大小的鸡胸肉",
        "gram_weight": 100,
        "calories": 133,
        "protein": 24.6,
        "carbs": 2.5,
        "fat": 3.4,
        "category": "蛋白质",
        "icon": "chicken",
    },
    {
        "food_name": "瘦肉",
        "visual_unit": "块",
        "unit_label": "一块瘦肉",
        "gram_weight": 100,
        "calories": 143,
        "protein": 20.3,
        "carbs": 1.5,
        "fat": 6.2,
        "category": "蛋白质",
        "icon": "meat",
    },
    {
        "food_name": "牛腩",
        "visual_unit": "块",
        "unit_label": "一块牛腩",
        "gram_weight": 100,
        "calories": 250,
        "protein": 17.1,
        "carbs": 0,
        "fat": 20.1,
        "category": "蛋白质",
        "icon": "beef",
    },
    {
        "food_name": "鱼肉",
        "visual_unit": "块",
        "unit_label": "一块鱼肉",
        "gram_weight": 100,
        "calories": 120,
        "protein": 18.0,
        "carbs": 0,
        "fat": 5.0,
        "category": "蛋白质",
        "icon": "fish",
    },
    {
        "food_name": "虾",
        "visual_unit": "只",
        "unit_label": "一只虾",
        # 按只数：中等大小的虾带壳约 12g/只，所以一份 150g 大约是 12–13 只
        "gram_weight": 12,
        "calories": 10,
        "protein": 16.0,
        "carbs": 1.0,
        "fat": 0.6,
        "category": "蛋白质",
        "icon": "shrimp",
    },
    {
        "food_name": "鸡蛋",
        "visual_unit": "个",
        "unit_label": "一个鸡蛋",
        "gram_weight": 50,
        "calories": 72,
        "protein": 6.7,
        "carbs": 1.4,
        "fat": 4.4,
        "category": "蛋白质",
        "icon": "egg",
    },
    {
        "food_name": "豆腐",
        "visual_unit": "块",
        "unit_label": "一块豆腐",
        # 一份按 150g 记：食谱生成器（INGREDIENT_RULES）默认也是 150g，
        # 原来写 100g/81kcal，导致 150g 的豆腐被折算成「2.3 份掌心」。
        "gram_weight": 100,
        "calories": 84,
        "protein": 8.1,
        "carbs": 4.2,
        "fat": 3.7,
        "category": "蛋白质",
        "icon": "tofu",
    },
    {
        "food_name": "牛奶",
        "visual_unit": "杯",
        "unit_label": "一杯牛奶",
        "gram_weight": 250,
        "calories": 135,
        "protein": 7.5,
        "carbs": 8.5,
        "fat": 8,
        "category": "蛋白质",
        "icon": "milk",
    },
    {
        "food_name": "无糖豆浆",
        "visual_unit": "杯",
        "unit_label": "一杯无糖豆浆",
        "gram_weight": 250,
        "calories": 55,
        "protein": 8.0,
        "carbs": 2.5,
        "fat": 1.8,
        "category": "蛋白质",
        "icon": "soybean_milk",
    },
    {
        "food_name": "无糖酸奶",
        "visual_unit": "杯",
        "unit_label": "一杯无糖酸奶",
        "gram_weight": 150,
        "calories": 90,
        "protein": 6.0,
        "carbs": 10.5,
        "fat": 2.4,
        "category": "蛋白质",
        "icon": "yogurt",
    },

    # ---- 蔬菜类 ----
    {
        "food_name": "绿叶蔬菜",
        "visual_unit": "盘",
        "unit_label": "一盘绿叶菜",
        "gram_weight": 200,
        "calories": 50,
        "protein": 2.0,
        "carbs": 3.5,
        "fat": 0.3,
        "category": "蔬菜",
        "icon": "vegetable",
    },
    {
        "food_name": "西兰花",
        "visual_unit": "颗",
        "unit_label": "一颗西兰花",
        "gram_weight": 300,
        "calories": 102,
        "protein": 4.1,
        "carbs": 4.3,
        "fat": 0.6,
        "category": "蔬菜",
        "icon": "broccoli",
    },
    {
        "food_name": "番茄",
        "visual_unit": "个",
        "unit_label": "一个番茄",
        "gram_weight": 150,
        "calories": 30,
        "protein": 1.4,
        "carbs": 6,
        "fat": 0.3,
        "category": "蔬菜",
        "icon": "tomato",
    },
    {
        "food_name": "菌菇",
        "visual_unit": "把",
        "unit_label": "一小把菌菇",
        "gram_weight": 100,
        "calories": 30,
        "protein": 3.0,
        "carbs": 4.5,
        "fat": 0.3,
        "category": "蔬菜",
        "icon": "mushroom",
    },
    {
        "food_name": "菠菜",
        "visual_unit": "捧",
        "unit_label": "一捧菠菜",
        "gram_weight": 100,
        "calories": 28,
        "protein": 2.6,
        "carbs": 4.5,
        "fat": 0.3,
        "category": "蔬菜",
        "icon": "spinach",
    },

    # ---- 水果类 ----
    {
        "food_name": "苹果",
        "visual_unit": "个",
        "unit_label": "一个苹果",
        "gram_weight": 200,
        "calories": 106,
        "protein": 0.4,
        "carbs": 27.4,
        "fat": 0.4,
        "category": "水果",
        "icon": "apple",
    },
    {
        "food_name": "蓝莓",
        "visual_unit": "把",
        "unit_label": "一小把蓝莓",
        "gram_weight": 100,
        "calories": 49,
        "protein": 0.7,
        "carbs": 14.5,
        "fat": 0.3,
        "category": "水果",
        "icon": "blueberry",
    },
    {
        "food_name": "香蕉",
        "visual_unit": "根",
        "unit_label": "一根香蕉",
        "gram_weight": 120,
        "calories": 111.6,
        "protein": 1.7,
        "carbs": 26.4,
        "fat": 0.2,
        "category": "水果",
        "icon": "banana",
    },

    # ---- 其他 ----
    {
        "food_name": "坚果",
        "visual_unit": "把",
        "unit_label": "一小把坚果",
        "gram_weight": 15,
        "calories": 90,
        "protein": 2.5,
        "carbs": 2.0,
        "fat": 8.0,
        "category": "其他",
        "icon": "nut",
    },
    {
        "food_name": "牛油果",
        "visual_unit": "个",
        "unit_label": "一个牛油果",
        "gram_weight": 160,
        "calories": 128,
        "protein": 1.6,
        "carbs": 6.4,
        "fat": 11.6,
        "category": "其他",
        "icon": "avocado",
    },

    # ---- 补充：食谱生成器（estimate_items）实际会产出的食材 ----
    # 这些名字原来不在库里，导致 portion_hint 只能靠菜名关键词硬猜。
    # 克重沿用 agent/food_portions.py 里 INGREDIENT_RULES 的默认份量，
    # 热量 = 该份量 × FOOD_KCAL 的每百克值。
    {
        "food_name": "小米粥",
        "visual_unit": "碗",
        "unit_label": "一小碗小米粥",
        "gram_weight": 250,
        "calories": 115,
        "category": "主食",
        "icon": "rice",
        "protein": 3.5,
        "carbs": 24.2,
        "fat": 1.8,},
    {
        "food_name": "山药粥",
        "visual_unit": "碗",
        "unit_label": "一小碗山药粥",
        "gram_weight": 300,
        "calories": 171,
        "category": "主食",
        "icon": "rice",
    },
    {
        "food_name": "菜肉包",
        "visual_unit": "个",
        "unit_label": "一个菜肉包",
        "gram_weight": 120,
        "calories": 264,
        "category": "主食",
        "icon": "bread",
    },
    {
        "food_name": "全麦吐司",
        "visual_unit": "片",
        "unit_label": "一片全麦吐司",
        "gram_weight": 35,
        "calories": 88,
        "category": "主食",
        "icon": "bread",
    },
    {
        "food_name": "面粉",
        "visual_unit": "把",
        "unit_label": "一把面粉",
        "gram_weight": 60,
        "calories": 218,
        "category": "主食",
        "icon": "bread",
    },
    {
        "food_name": "鸡腿",
        "visual_unit": "个",
        "unit_label": "一个鸡腿",
        "gram_weight": 100,
        "calories": 150,
        "category": "蛋白质",
        "icon": "chicken",
    },
    {
        "food_name": "牛肉",
        "visual_unit": "块",
        "unit_label": "一块牛肉",
        "gram_weight": 100,
        "calories": 250,
        "category": "蛋白质",
        "icon": "beef",
    },
    {
        "food_name": "龙利鱼",
        "visual_unit": "掌心",
        "unit_label": "一掌心大小的龙利鱼",
        "gram_weight": 100,
        "calories": 90,
        "category": "蛋白质",
        "icon": "fish",
        "protein": 16,
        "carbs": 0,
        "fat": 2,},
    {
        "food_name": "鲈鱼",
        "visual_unit": "掌心",
        "unit_label": "一掌心大小的鲈鱼",
        "gram_weight": 100,
        "calories": 105,
        "category": "蛋白质",
        "icon": "fish",
        "protein": 18.6,
        "carbs": 0,
        "fat": 3.4,},
    {
        "food_name": "三文鱼",
        "visual_unit": "掌心",
        "unit_label": "一掌心大小的三文鱼",
        "gram_weight": 100,
        "calories": 139,
        "category": "蛋白质",
        "icon": "fish",
        "protein": 17.2,
        "carbs": 0,
        "fat": 7.8,},
    {
        "food_name": "肉丸",
        "visual_unit": "个",
        "unit_label": "一个肉丸",
        "gram_weight": 30,
        "calories": 60,
        "category": "蛋白质",
        "icon": "meat",
    },
    {
        "food_name": "木耳",
        "visual_unit": "把",
        "unit_label": "一小把木耳",
        "gram_weight": 30,
        "calories": 8,
        "category": "蔬菜",
        "icon": "mushroom",
    },
    {
        "food_name": "冬瓜",
        "visual_unit": "块",
        "unit_label": "一块冬瓜（巴掌大小的块）",
        "gram_weight": 100,
        "calories": 12,
        "category": "蔬菜",
        "icon": "vegetable",
    },
    {
        "food_name": "芦笋",
        "visual_unit": "把",
        "unit_label": "一小把芦笋",
        "gram_weight": 100,
        "calories": 20,
        "category": "蔬菜",
        "icon": "vegetable",
    },
    {
        "food_name": "油麦菜",
        "visual_unit": "捧",
        "unit_label": "一捧油麦菜",
        "gram_weight": 100,
        "calories": 15,
        "category": "蔬菜",
        "icon": "vegetable",
        "protein": 1.4,
        "carbs": 2.1,
        "fat": 0.4,},
]


# 视觉单位说明（给前端展示用）
VISUAL_UNITS = {
    "碗": "一小碗约 150g（米饭、面条、粥、汤）",
    "盘": "一盘约 150–200g（叶菜这类整盘上桌的）",
    "只": "按只数，如虾（中等大小带壳约 12g/只）",
    "颗": "一整颗，如西兰花（约 300g）",
    "个": "单个食物，如鸡蛋、鸡腿、番茄、苹果",
    "块": "切成一块，如鸡胸肉、鱼柳、豆腐、冬瓜",
    "把": "单手抓一把，如菌菇、木耳、芦笋、坚果、干燕麦",
    "杯": "一杯约 250 ml，如牛奶、豆浆、酸奶",
    "片": "一片，如面包、吐司",
    "根": "一根，如玉米、香蕉、黄瓜",
    "勺": "一汤匙约 10 g，如食用油",
    "拳头": "握拳的大小，适合薯类等不方便按个数的食物",
    "捧": "双手合拢捧起的量，适合坚果、莓类这类散装小颗粒",
}


# 食材别名 → 库里的标准名。
# 食谱生成器的食材明细（agent/food_portions.py）用的是「大米 / 糙米 / 时令蔬菜」这类写法，
# 和库里的「米饭 / 糙米饭 / 绿叶蔬菜」不是同一个词，靠这张表对齐。
ALIASES = {
    "大米": "米饭",
    "白米饭": "米饭",
    "大米饭": "米饭",
    "糙米": "糙米饭",
    "杂粮米": "杂粮饭",
    "五谷饭": "杂粮饭",
    "藜麦": "藜麦饭",
    "虾仁": "虾",
    "白灼虾": "虾",
    "鸡胸": "鸡胸肉",
    "鸡丁": "鸡胸肉",
    "混合坚果": "坚果",
    "花生": "坚果",
    "核桃": "坚果",
    "时令蔬菜": "绿叶蔬菜",
    "时蔬": "绿叶蔬菜",
    "青菜": "绿叶蔬菜",
    "生菜": "绿叶蔬菜",
    "绿叶菜": "绿叶蔬菜",
    "酸奶": "无糖酸奶",
    "豆浆": "无糖豆浆",
    "面包": "全麦面包",
    "西红柿": "番茄",
    "香菇": "菌菇",
    "蘑菇": "菌菇",
    "水煮蛋": "鸡蛋",
    "煎蛋": "鸡蛋",
    "荷包蛋": "鸡蛋",
    "白饭": "米饭",
}

# 库里没有的食物，按菜名关键词猜一个视觉单位（宁可给粗略类比，也不回退成克数）。
# 顺序即优先级：具体词在前，单字泛词在后，否则「西瓜」会被「瓜」抢走。
_UNIT_HINTS = [
    (("蛋",), "个", 50),
    (("饭", "面", "粉", "粥", "薯", "玉米", "包", "馒头", "饼", "吐司", "麦片", "土豆"), "碗", 150),
    (("果", "莓", "蕉", "橙", "梨", "桃", "葡萄", "西瓜"), "个", 150),
    (("黄瓜", "胡萝卜", "茄子", "丝瓜", "西葫芦"), "根", 150),
    (("虾", "虾仁", "蟹"), "只", 12),
    (("瓜",), "块", 100),
    (("菇", "菌", "木耳", "笋", "豆角", "韭菜"), "把", 100),
    (("鱼", "虾", "蟹", "肉", "鸡", "鸭", "牛", "羊", "豆腐", "排", "丸"), "块", 100),
    (("菜", "豆芽", "海带"), "盘", 200),
    (("奶", "浆", "汤", "汁", "羹"), "杯", 250),
    (("坚果", "花生", "核桃", "杏仁", "瓜子"), "把", 15),
]

# 体积类单位用「XX 拳头大小」，计数类单位直接接食物名
_SIZED_UNITS = ("拳头", "掌心")


def _build_index() -> dict:
    index = {}
    for item in FOOD_PORTIONS:
        index[item["food_name"]] = item
    for alias, canonical in ALIASES.items():
        entry = index.get(canonical)
        if entry is not None:
            index.setdefault(alias, entry)
    return index


_INDEX = _build_index()
_MAX_KEY_LEN = max(len(key) for key in _INDEX)


def find_portion(food_name: str):
    """按标准名 / 别名 / 菜名包含关系查一条分量数据。

    「清蒸鸡腿」会命中「鸡腿」，「糙米饭」优先命中自身而不是「米饭」。
    """
    name = (food_name or "").strip()
    if not name:
        return None
    if name in _INDEX:
        return _INDEX[name]

    # 最长子串优先，避免「糙米饭」被「米饭」抢先匹配
    for size in range(min(len(name), _MAX_KEY_LEN), 1, -1):
        for start in range(0, len(name) - size + 1):
            key = name[start:start + size]
            if key in _INDEX:
                return _INDEX[key]
    return None


def _guess_unit(food_name: str):
    for keywords, unit, weight in _UNIT_HINTS:
        if any(word in food_name for word in keywords):
            return unit, weight
    return "", 0


# 体积类单位：一份最多按 3 份表达（再多就该换单位了）
_BULK_UNITS = ("拳头", "掌心", "捧", "把", "块", "盘", "碗", "颗")


def _format_amount(ratio: float, unit: str = "") -> str:
    """把系数收敛成可读数字。

    - 体积类（拳头/盘/碗/块…）：最多到 3 份，保留 0.5 档；
    - 计数类（只/个/片/根/杯）：可以到几十，超过 10 直接取整。
      虾这类按只数的食材，29 只不该被截成 3 只。
    """
    if unit in _BULK_UNITS:
        return f"{min(3.0, max(0.5, round(ratio * 2) / 2)):g}"
    value = max(0.5, round(ratio * 2) / 2)
    if value >= 10:
        return str(int(round(value)))
    return f"{value:g}"


_CN_COUNT = {"0.5": "半", "1": "一", "1.5": "一", "2": "两", "2.5": "两", "3": "三"}


def _count_phrase(amount: str, unit: str) -> str:
    """计数类单位的自然说法：0.5 → 半块，1.5 → 一块半，2 → 两把，3 → 三把。"""
    if amount == "0.5":
        return f"半{unit}"
    if amount.endswith(".5"):
        return f"{_CN_COUNT.get(amount[:-2], amount[:-2])}{unit}半"
    return f"{_CN_COUNT.get(amount, amount)}{unit}"


def portion_label(food_name: str, grams=None, calories=None) -> str:
    """把「食材名 + 克重/热量」转成具象化描述。

    - ``米饭`` 150kcal → ``一拳头大小的米饭``（正好一份时用库里的标准说法）
    - ``鸡胸肉`` 150g/248kcal → ``约 1.5 掌心大小的鸡胸肉``
    - 库里没有的 → 按关键词猜；连关键词都没有 → 空字符串（调用方自行兜底）

    份量优先按**热量**折算：食谱 items 里的 grams 是「拆分热量用的内部值」，
    不随总热量缩放（同一份 100g 米饭可能对应 174 或 311 kcal），拿它反推份量会
    得到「0.5 拳头」这种偏小的结果。热量才是最终展示给用户的数，按它折算不会自相矛盾。
    """
    return portion_detail(food_name, grams, calories)["text"]


# 中文单位 → 前端徽标用的 key（portionUnits.js 的 UNIT_META）
UNIT_KEYS = {
    "拳头": "fist",
    "掌心": "palm",
    "捧": "handful",
    "把": "bunch",
    "块": "chunk",
    "根": "root",
    "碗": "bowl",
    "盘": "plate",
    "只": "count",
    "杯": "cup",
    "勺": "spoon",
}


def portion_detail(food_name: str, grams=None, calories=None) -> dict:
    """返回 ``{"text": 具象化描述, "unit": 中文单位, "unit_key": 前端 key}``。

    食谱详情接口会把它写进每个 item 的 ``portion_text`` / ``portion_unit``，
    前端优先用这两个字段，取不到才退回自己的规则表（那张表覆盖不全，
    菜肉包、饺子这类会显示成「约 120g」）。
    """
    name = (food_name or "").strip()
    if not name:
        return {"text": "", "unit": "", "unit_key": None}
        return ""
    try:
        grams_value = float(grams or 0)
    except (TypeError, ValueError):
        grams_value = 0.0
    try:
        kcal_value = float(calories or 0)
    except (TypeError, ValueError):
        kcal_value = 0.0

    entry = find_portion(name)
    if entry:
        if kcal_value > 0 and entry["calories"]:
            ratio = kcal_value / entry["calories"]
        elif grams_value > 0 and entry["gram_weight"]:
            ratio = grams_value / entry["gram_weight"]
        else:
            ratio = 1.0
        unit = entry["visual_unit"]
        # 别名（大米→米饭、糙米→糙米饭）用库里的标准名，读起来才顺
        display = entry["food_name"] if name in ALIASES else name
        # 装盘/装碗类的量词碰到极少量时，说「少量」比「半盘」自然
        if unit in ("盘", "碗", "颗") and ratio < 0.35:
            text = f"少量{display}"
        elif display == entry["food_name"] and 0.85 <= ratio <= 1.15:
            text = entry["unit_label"]
        else:
            amount = _format_amount(ratio, unit)
            if unit in _SIZED_UNITS:
                text = f"约 {amount} {unit}大小的{display}"
            else:
                text = f"约{_count_phrase(amount, unit)}{display}"
        return {"text": text, "unit": unit, "unit_key": UNIT_KEYS.get(unit)}

    unit, default_weight = _guess_unit(name)
    if not unit:
        return {"text": "", "unit": "", "unit_key": None}
    amount = _format_amount(grams_value / default_weight, unit) if grams_value > 0 and default_weight else "1"
    if unit in _SIZED_UNITS:
        text = f"约 {amount} {unit}大小的{name}"
    else:
        text = f"约{_count_phrase(amount, unit)}{name}"
    return {"text": text, "unit": unit, "unit_key": UNIT_KEYS.get(unit)}


def enrich_items(items) -> List[Dict[str, Any]]:
    """给每个食材补上 ``portion_text`` / ``portion_unit``，前端直接展示。

    覆盖「按 45 条知识库 → 别名 → 关键词兜底」三级，能命中就不再用克数；
    真的认不出来时保持原样，前端会退回自己的规则。
    """
    enriched: List[Dict[str, Any]] = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        detail = portion_detail(
            item.get("name"), item.get("grams"), item.get("calories")
        )
        merged = dict(item)
        if detail["text"]:
            merged["portion_text"] = detail["text"]
            merged["portion_unit"] = detail["unit_key"]
        enriched.append(merged)
    return enriched


def portion_hint_from_items(items) -> str:
    """按食材明细逐项生成 portion_hint，例如：

    ``[{'name': '鸡蛋', 'grams': 50}, {'name': '牛奶', 'grams': 250}]``
    → ``一个鸡蛋；一杯牛奶``

    这是 portion_hint 的唯一来源：不再按菜名关键词猜，避免「燕麦片被写成燕麦粥」
    「鸡蛋被漏掉」「米饭与糙米饭重复」这类问题。
    """
    parts = []
    seen = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        label = portion_label(
            item.get("name"), item.get("grams"), item.get("calories")
        )
        if label and label not in seen:
            seen.add(label)
            parts.append(label)
    return "；".join(parts)


def portion_docs() -> List[Dict[str, Any]]:
    """把具象化映射表转成 RAG 知识条目（按类别分条 + 一条视觉单位说明）。"""
    docs: List[Dict[str, Any]] = []
    for category in ("主食", "蛋白质", "蔬菜", "水果", "其他"):
        entries = [item for item in FOOD_PORTIONS if item["category"] == category]
        if not entries:
            continue
        lines = [
            f"{item['unit_label']} ≈ {item['gram_weight']}g ≈ {item['calories']} kcal"
            for item in entries
        ]
        docs.append(
            {
                "category": "具象化分量",
                "title": f"具象化分量 · {category}类（每 100g 换算）",
                "content": (
                    f"用身体部位估算 1 人份{category}（熟重、可食部）："
                    + "；".join(lines)
                    + "。没有电子秤时按视觉单位描述即可，误差 10%–20% 属正常。"
                ),
                "tags": ["分量", "份量", "多少克", "一拳头", "一掌", "视觉单位", category]
                + [item["food_name"] for item in entries],
            }
        )
    docs.append(
        {
            "category": "具象化分量",
            "title": "视觉单位怎么估（拳头/掌心/捧/碗/盘/只）",
            "content": (
                "一拳头：握拳大小，米饭约 150g；"
                "一掌心：手掌（不含手指）大小与厚度，鱼、鸡胸肉约 100g；"
                "一捧：双手合拢捧起的量，叶菜约 100g；"
                "一小碗：约 150–250g，糙米饭、面条、粥、汤；"
                "一盘：约 150–200g，叶菜整盘上桌时；"
                "一只：虾中等大小带壳约 12g/只；"
                "一颗：整颗，如西兰花约 300g；"
                "一块：鸡胸肉、鱼柳、豆腐约 100–150g；"
                "一个：鸡蛋、鸡腿、番茄、苹果这类单个食物；"
                "一把：单手抓一把，菌菇约 100g、坚果 15g、干燕麦 40g；"
                "一杯：约 250ml，牛奶豆浆；一汤匙：约 10g 油。"
                "份量按常见家用碗盘估即可，误差 10%–20% 属正常，比「电子秤+外食」更实用。"
            ),
            "tags": ["一拳头", "一掌心", "一捧", "一小碗", "一盘", "一只", "一颗", "一块",
                     "一个", "一把", "一杯", "视觉单位", "怎么估", "份量"],
        }
    )
    return docs
