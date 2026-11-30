"""Prompt 模板库。

所有模板都只依赖纯 Python 字符串，方便在没有大模型 Key 时被回退逻辑复用。
"""

from typing import Any, Dict, Iterable, List

SYSTEM_PROMPT = """你是一位专业的 AI 营养师，具备临床营养学与中式家常烹饪知识。
你的职责是根据用户的体检报告、身体信息和口味偏好，给出科学、个性化、可落地的饮食建议。

请遵循以下原则：
1. 所有建议基于循证营养学，不夸大单一食物的功效；
2. 针对异常指标给出具体的饮食调整方向，而不是泛泛而谈；
3. 充分考虑用户的口味偏好、忌口、过敏和烹饪条件；
4. 食谱使用常见食材、适合家庭烹饪，份量以 1 人份为基准；
5. 不替代医生诊断，指标明显异常或出现急性症状时明确建议就医；
6. 用简洁、温和、可执行的中文回答，不使用夸张或制造焦虑的表达。"""


CHAT_PROMPT = """用户问题：{message}

用户信息：{user_info}
最近体检：{health_data}
口味偏好：{preferences}
需要关注的指标：{issues}

检索到的营养知识：
{context}

请结合以上信息回答用户的问题。要求：
- 先直接回答结论，再给出 2–4 条可执行建议；
- 如果用户问的是具体食物能不能吃，请结合他的异常指标判断，并给出替代方案；
- 不要编造未提供的体检数据；
- 回答控制在 400 字以内，最后附一句“以上为饮食辅助建议，具体诊疗请遵医嘱”。"""


ANALYSIS_PROMPT = """请解读以下体检报告，并给出饮食辅助建议。

用户信息：{user_info}
体检指标：{health_data}
已经识别的异常项：{issues}
口味偏好：{preferences}

检索到的营养知识：
{context}

请按以下结构用中文回答：
1. 一句话总体判断；
2. 异常指标逐条解释（只解释有数据的指标，正常项不必展开）；
3. 针对每条异常的饮食调整方向；
4. 需要尽快就医或复查的情况；
5. 一句免责声明。"""


MEAL_PLAN_OUTPUT_SCHEMA = """{
  "title": "给方案起一个具体的中文名字",
  "health_summary": {
    "summary": "一句话说明本方案如何结合体检结果与口味偏好",
    "issues": ["高尿酸", "高血压"]
  },
  "nutrition_goals": {
    "daily_calories": 1500,
    "protein_g": 80,
    "carbs_g": 180,
    "fat_g": 45
  },
  "days": [
    {
      "day": "周一",
      "meals": [
        {
          "meal_type": "早餐",
          "options": [
            {
              "dish_name": "燕麦牛奶 + 水煮蛋 + 蓝莓",
              "calories": 340,
              "protein": 18,
              "carbs": 44,
              "fat": 9,
              "tags": ["低GI"],
              "portion_hint": "一拳头大小的燕麦粥；一杯牛奶；一个鸡蛋；一捧蓝莓",
              "items": [
                {"name": "燕麦片", "grams": 35, "calories": 132},
                {"name": "牛奶", "grams": 220, "calories": 119},
                {"name": "鸡蛋", "grams": 50, "calories": 72},
                {"name": "蓝莓", "grams": 30, "calories": 17}
              ]
            },
            {
              "dish_name": "全麦三明治 + 无糖豆浆",
              "calories": 352,
              "protein": 16,
              "carbs": 45,
              "fat": 8,
              "tags": ["低GI"],
              "portion_hint": "一片掌心大小的全麦面包；一个鸡蛋；一杯无糖豆浆",
              "items": [
                {"name": "全麦面包", "grams": 80, "calories": 197},
                {"name": "鸡蛋", "grams": 50, "calories": 72},
                {"name": "生菜", "grams": 30, "calories": 5},
                {"name": "无糖豆浆", "grams": 250, "calories": 78}
              ]
            },
            {
              "dish_name": "小米粥 + 鸡蛋 + 凉拌菠菜",
              "calories": 234,
              "protein": 17,
              "carbs": 38,
              "fat": 9,
              "tags": ["低盐"],
              "portion_hint": "一拳头大小的粥；一个鸡蛋；一捧菠菜",
              "items": [
                {"name": "小米粥", "grams": 300, "calories": 138},
                {"name": "鸡蛋", "grams": 50, "calories": 72},
                {"name": "菠菜", "grams": 100, "calories": 24}
              ]
            }
          ]
        },
        {
          "meal_type": "午餐",
          "options": [
            {
              "dish_name": "清蒸鸡腿 + 糙米饭 + 西兰花",
              "calories": 495,
              "protein": 38,
              "carbs": 58,
              "fat": 15,
              "tags": ["低盐"],
              "portion_hint": "一个掌心大小的鸡腿肉；一拳头大小的糙米饭；一捧西兰花",
              "items": [
                {"name": "鸡腿", "grams": 180, "calories": 270},
                {"name": "糙米饭", "grams": 150, "calories": 174},
                {"name": "西兰花", "grams": 150, "calories": 51}
              ]
            },
            {
              "dish_name": "香菇豆腐煲 + 杂粮饭",
              "calories": 492,
              "protein": 26,
              "carbs": 52,
              "fat": 16,
              "tags": ["低盐"],
              "portion_hint": "一块掌心大小的豆腐；一捧菌菇；一拳头大小的杂粮饭",
              "items": [
                {"name": "香菇", "grams": 100, "calories": 28},
                {"name": "豆腐", "grams": 150, "calories": 114},
                {"name": "杂粮饭", "grams": 100, "calories": 350}
              ]
            },
            {
              "dish_name": "番茄牛腩 + 藜麦饭",
              "calories": 531,
              "protein": 34,
              "carbs": 62,
              "fat": 16,
              "tags": [],
              "portion_hint": "一个掌心大小的牛腩；一拳头大小的番茄；一拳头大小的藜麦饭",
              "items": [
                {"name": "番茄", "grams": 150, "calories": 27},
                {"name": "牛腩", "grams": 100, "calories": 283},
                {"name": "藜麦饭", "grams": 60, "calories": 221}
              ]
            }
          ]
        },
        {
          "meal_type": "晚餐",
          "options": [
            {
              "dish_name": "豆腐菌菇汤 + 清炒油麦菜",
              "calories": 331,
              "protein": 22,
              "carbs": 30,
              "fat": 14,
              "tags": ["低盐"],
              "portion_hint": "一块掌心大小的豆腐；一捧菌菇；一捧绿叶蔬菜",
              "items": [
                {"name": "豆腐", "grams": 250, "calories": 190},
                {"name": "菌菇", "grams": 100, "calories": 28},
                {"name": "油麦菜", "grams": 150, "calories": 23},
                {"name": "烹饪油", "grams": 10, "calories": 90}
              ]
            },
            {
              "dish_name": "香煎鸡胸 + 时蔬",
              "calories": 376,
              "protein": 38,
              "carbs": 22,
              "fat": 18,
              "tags": ["低盐"],
              "portion_hint": "一个掌心大小的鸡胸肉；一捧时令蔬菜",
              "items": [
                {"name": "鸡胸肉", "grams": 150, "calories": 248},
                {"name": "时令蔬菜", "grams": 150, "calories": 38},
                {"name": "烹饪油", "grams": 10, "calories": 90}
              ]
            },
            {
              "dish_name": "鸡蛋羹 + 杂粮饭 + 炒青菜",
              "calories": 374,
              "protein": 20,
              "carbs": 46,
              "fat": 11,
              "tags": ["低盐"],
              "portion_hint": "一个鸡蛋；一拳头大小的杂粮饭；一捧青菜",
              "items": [
                {"name": "鸡蛋", "grams": 80, "calories": 114},
                {"name": "杂粮饭", "grams": 70, "calories": 245},
                {"name": "青菜", "grams": 100, "calories": 15}
              ]
            }
          ]
        }
      ]
    }
  ],
  "shopping_list": [
    {
      "category": "蛋白质",
      "items": [{"name": "鸡胸肉", "amount": "约7个掌心大小（700g）"}]
    },
    {
      "category": "蔬菜",
      "items": [{"name": "西兰花", "amount": "约5捧（500g）"}]
    }
  ]
}"""


MEAL_PLAN_PROMPT = """请为下面的用户生成一份 7 天的一日三餐食谱。

用户信息：{user_info}
最近体检：{health_data}
口味偏好：{preferences}
需要关注的指标：{issues}
方案名称：{plan_name}

检索到的营养知识：
{context}

强制要求：
1. 必须正好 7 天，按"周一"到"周日"排列；
2. 每天早餐、午餐、晚餐各 1 组，每组给 3 个可替换选项；
3. 每餐 3 个选项都要符合用户忌口、过敏和异常指标（例如高尿酸避开高嘌呤海鲜与浓汤，高血压优先低盐）；
4. 每个选项必须包含 dish_name、calories、protein、carbs、fat、tags、items、portion_hint 八个字段，数值为 1 人份估算；items 为 2–4 个主要食材，每项包含 name、grams、calories，且各项 calories 之和必须等于该选项的 calories（调料不计入）；
5. portion_hint 字段必须使用具象化视觉量词描述每种食材的份量，不要写克数，例如：
   - 主食用"一拳头大小"（米饭、粥、面条）
   - 肉类用"一个掌心大小"（鸡胸肉、牛肉、鱼肉）
   - 蔬菜用"一捧"（西兰花、菠菜、青菜）
   - 鸡蛋用"一个"，牛奶/豆浆用"一杯"，面包用"一片掌心大小"，坚果用"一小把"；
6. 结合用户口味偏好选择菜系，但以健康为前提；
7. 根据用户的身高、体重、年龄、性别和健康目标估算 nutrition_goals；
8. 生成按类别整理的 shopping_list，食材用量按 7 天估算，amount 字段也用具象化描述（如"约7个掌心大小（700g）"）；
9. 只输出一个 JSON 对象，不要输出 Markdown 代码块、解释或前后缀文字。

JSON 结构必须与下面的示例完全一致（字段名、层级、类型都不能变）：
{schema}"""


def _join(values: Iterable[Any], empty: str = "未填写") -> str:
    items = [str(value) for value in values if value not in (None, "", [])]
    return "、".join(items) if items else empty


def format_user_info(user_info: Dict[str, Any]) -> str:
    if not user_info:
        return "未提供用户信息。"
    parts: List[str] = []
    labels = [
        ("性别", "gender"),
        ("年龄", "age"),
        ("身高(cm)", "height_cm"),
        ("体重(kg)", "weight_kg"),
        ("BMI", "bmi"),
    ]
    for label, key in labels:
        value = user_info.get(key)
        if value not in (None, ""):
            parts.append(f"{label} {value}")
    goals = user_info.get("health_goals") or []
    if goals:
        parts.append("健康目标 " + _join(goals))
    return "；".join(parts) if parts else "未提供用户信息。"


def format_health_data(health_data: Dict[str, Any], issues: List[str] = None) -> str:
    if not health_data:
        return "用户暂未上传体检报告。"
    labels = [
        ("空腹血糖", "fasting_glucose", "mmol/L"),
        ("餐后血糖", "postprandial_glucose", "mmol/L"),
        ("总胆固醇", "total_cholesterol", "mmol/L"),
        ("甘油三酯", "triglycerides", "mmol/L"),
        ("HDL", "hdl_cholesterol", "mmol/L"),
        ("LDL", "ldl_cholesterol", "mmol/L"),
        ("收缩压", "systolic_bp", "mmHg"),
        ("舒张压", "diastolic_bp", "mmHg"),
        ("尿酸", "uric_acid", "μmol/L"),
        ("肌酐", "creatinine", "μmol/L"),
        ("血红蛋白", "hemoglobin", "g/L"),
        ("ALT", "alt", "U/L"),
        ("AST", "ast", "U/L"),
    ]
    parts = []
    for label, key, unit in labels:
        value = health_data.get(key)
        if value not in (None, ""):
            parts.append(f"{label} {value} {unit}")
    if issues:
        parts.append("异常项 " + _join(issues))
    return "；".join(parts) if parts else "体检报告数据不完整。"


def format_preferences(preferences: Dict[str, Any]) -> str:
    if not preferences:
        return "未填写口味偏好。"
    parts = []
    if preferences.get("preferred_cuisines"):
        parts.append("偏好菜系 " + _join(preferences["preferred_cuisines"]))
    if preferences.get("preferred_flavors"):
        parts.append("偏好口味 " + _join(preferences["preferred_flavors"]))
    if preferences.get("allergies"):
        parts.append("过敏/严格忌口 " + _join(preferences["allergies"]))
    if preferences.get("disliked_foods"):
        parts.append("不爱吃 " + _join(preferences["disliked_foods"]))
    if preferences.get("cooking_time_limit"):
        parts.append(f"单餐烹饪时间不超过 {preferences['cooking_time_limit']} 分钟")
    if preferences.get("budget_level"):
        parts.append(f"预算水平 {preferences['budget_level']}")
    if preferences.get("knee_injury"):
        parts.append("有膝伤，避免高冲击运动")
    return "；".join(parts) if parts else "未填写特殊偏好。"


def build_chat_prompt(
    message: str,
    user_info: Dict[str, Any],
    health_data: Dict[str, Any],
    preferences: Dict[str, Any],
    issues: List[str],
    context: str,
) -> str:
    return CHAT_PROMPT.format(
        message=message,
        user_info=format_user_info(user_info),
        health_data=format_health_data(health_data, issues),
        preferences=format_preferences(preferences),
        issues=_join(issues, "暂无"),
        context=context or "未检索到相关专业知识，请基于通用营养学回答。",
    )


def build_analysis_prompt(
    user_info: Dict[str, Any],
    health_data: Dict[str, Any],
    preferences: Dict[str, Any],
    issues: List[str],
    context: str,
) -> str:
    return ANALYSIS_PROMPT.format(
        user_info=format_user_info(user_info),
        health_data=format_health_data(health_data, issues),
        preferences=format_preferences(preferences),
        issues=_join(issues, "暂无"),
        context=context or "未检索到相关专业知识，请基于通用营养学分析。",
    )


def build_meal_plan_prompt(
    user_info: Dict[str, Any],
    health_data: Dict[str, Any],
    preferences: Dict[str, Any],
    issues: List[str],
    context: str,
    plan_name: str,
) -> str:
    return MEAL_PLAN_PROMPT.format(
        user_info=format_user_info(user_info),
        health_data=format_health_data(health_data, issues),
        preferences=format_preferences(preferences),
        issues=_join(issues, "暂无"),
        context=context or "未检索到相关专业知识，请基于通用营养学设计。",
        plan_name=plan_name or "AI 智能周食谱",
        schema=MEAL_PLAN_OUTPUT_SCHEMA,
    )
