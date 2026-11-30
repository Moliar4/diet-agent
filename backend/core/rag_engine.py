from typing import Any

from ..knowledge_base.init_data import KNOWLEDGE_DOCS

from . import llm_client
from .vector_store import vector_store

SYSTEM_PROMPT = """你是一位专业的 AI 营养师，具备临床营养学知识。
你的职责是根据用户的体检报告和口味偏好，提供科学、个性化、可落地的饮食建议。
原则：
1. 建议基于循证营养学；
2. 针对异常指标给出具体调整方向；
3. 充分考虑用户口味与忌口；
4. 食谱适合家庭烹饪；
5. 不替代医生诊断，指标严重异常时建议就医。"""


def _value(report: Any, field: str):
    if report is None:
        return None
    if isinstance(report, dict):
        return report.get(field)
    return getattr(report, field, None)


def detect_issues(report: Any) -> list[str]:
    issues: list[str] = []
    if report is None:
        return issues

    glucose = _value(report, "fasting_glucose")
    postprandial = _value(report, "postprandial_glucose")
    cholesterol = _value(report, "total_cholesterol")
    triglycerides = _value(report, "triglycerides")
    ldl = _value(report, "ldl_cholesterol")
    systolic = _value(report, "systolic_bp")
    diastolic = _value(report, "diastolic_bp")
    uric_acid = _value(report, "uric_acid")
    alt = _value(report, "alt")
    ast = _value(report, "ast")
    hemoglobin = _value(report, "hemoglobin")

    if glucose is not None and glucose > 6.1:
        issues.append("高血糖")
    if postprandial is not None and postprandial > 7.8:
        issues.append("餐后血糖偏高")
    if cholesterol is not None and cholesterol > 5.2:
        issues.append("高胆固醇")
    if triglycerides is not None and triglycerides > 1.7:
        issues.append("高甘油三酯")
    if ldl is not None and ldl > 3.4:
        issues.append("低密度脂蛋白偏高")
    if (systolic is not None and systolic >= 140) or (
        diastolic is not None and diastolic >= 90
    ):
        issues.append("高血压")
    if uric_acid is not None and uric_acid > 420:
        issues.append("高尿酸")
    if (alt is not None and alt > 40) or (ast is not None and ast > 40):
        issues.append("肝功能指标偏高")
    if hemoglobin is not None and hemoglobin < 120:
        issues.append("血红蛋白偏低")
    return issues


def retrieve(query: str, top_k: int = 5) -> list[dict]:
    """关键词检索，替代没有 Embedding Key 时的向量检索。

    打分按命中标签的**长度**加权：「膝盖不好」命中 4 字标签，比命中「运动」这种
    2 字泛标签更具体，排序更准；同分时保持知识库原有顺序（人工排的优先级）。
    """
    scored = []
    for index, doc in enumerate(KNOWLEDGE_DOCS):
        score = sum(len(tag) for tag in doc["tags"] if tag in query)
        if score:
            scored.append((score, -index, doc))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    docs = [doc for _, _, doc in scored[:top_k]]
    return docs or KNOWLEDGE_DOCS[:top_k]


async def retrieve_async(query: str, top_k: int = 5) -> list[dict]:
    """优先 ChromaDB 向量检索；没有向量库 / Embedding Key 时用关键词检索。"""
    if vector_store.available:
        docs = await vector_store.search(query, top_k=top_k)
        if docs:
            return docs
    return retrieve(query, top_k=top_k)


def build_context(docs: list[dict]) -> str:
    if not docs:
        return "未找到相关专业知识，将基于通用营养学知识回答。"
    parts = ["以下是相关的营养学知识参考："]
    for index, doc in enumerate(docs, 1):
        parts.append(f"【知识{index}】{doc['title']}\n{doc['content']}")
    return "\n\n".join(parts)


def _report_brief(report: Any) -> str:
    if not report:
        return "用户暂未上传体检报告。"
    keys = [
        ("空腹血糖", "fasting_glucose", "mmol/L"),
        ("总胆固醇", "total_cholesterol", "mmol/L"),
        ("甘油三酯", "triglycerides", "mmol/L"),
        ("收缩压", "systolic_bp", "mmHg"),
        ("舒张压", "diastolic_bp", "mmHg"),
        ("尿酸", "uric_acid", "μmol/L"),
    ]
    parts = []
    for label, field, unit in keys:
        value = _value(report, field)
        if value is not None:
            parts.append(f"{label} {value} {unit}")
    return "；".join(parts) if parts else "体检报告数据不完整。"


def mock_analysis(report: Any) -> str:
    if not report:
        return (
            "还没有体检报告，暂时无法做指标分析。\n\n"
            "建议先在「体征库」录入或上传最近一次体检报告，我会结合血糖、血压、"
            "血脂和尿酸给出针对性的饮食方向。"
        )

    issues = detect_issues(report)
    lines = [f"根据你最近一次体检：{_report_brief(report)}。", ""]

    if not issues:
        lines.append("目前没有发现明显超出参考范围的指标，整体状态不错。")
        lines.append("饮食上继续保持三餐规律、蔬菜充足、主食粗细搭配即可。")
    else:
        lines.append("需要重点关注：" + "、".join(issues) + "。")
        advice = {
            "高血糖": "主食换成燕麦、糙米、藜麦等低 GI 食物，先吃菜和蛋白质再吃主食。",
            "餐后血糖偏高": "控制单餐主食量，避免甜饮料和精制点心，饭后散步 15 分钟。",
            "高胆固醇": "减少肥肉、油炸和动物油，增加燕麦、豆类、深海鱼和蔬菜。",
            "高甘油三酯": "少喝酒和含糖饮料，控制精制碳水，增加有氧运动。",
            "低密度脂蛋白偏高": "减少饱和脂肪和反式脂肪，适量坚果与橄榄油替代动物油。",
            "高血压": "每日食盐控制在 5 克以内，少吃腌制品和重口味酱料。",
            "高尿酸": "限制内脏、浓汤、虾蟹和啤酒，每天饮水 2000 毫升以上。",
            "肝功能指标偏高": "减少酒精和油炸食品，控制总热量，保证优质蛋白。",
            "血红蛋白偏低": "适量增加瘦肉、动物血、豆类和富含维生素 C 的蔬果。",
        }
        for issue in issues:
            if issue in advice:
                lines.append(f"• {issue}：{advice[issue]}")

    lines.extend(
        [
            "",
            "接下来可以这样做：",
            "1. 在「口味偏好」里补充忌口和菜系，生成食谱时我会避开；",
            "2. 在「智能食谱」生成一周方案，每餐都会给 3 个可替换选项；",
            "3. 指标明显异常时请及时就医，饮食建议只作为辅助。",
        ]
    )
    return "\n".join(lines)


def mock_chat(message: str, report: Any, preferences: Any) -> str:
    text = message.strip()
    issues = detect_issues(report)
    pref_text = ""
    if preferences:
        cuisines = getattr(preferences, "preferred_cuisines", None) or []
        flavors = getattr(preferences, "preferred_flavors", None) or []
        allergies = getattr(preferences, "allergies", None) or []
        if cuisines:
            pref_text += f"你偏好{'、'.join(cuisines)}；"
        if flavors:
            pref_text += f"口味上偏好{'、'.join(flavors)}；"
        if allergies:
            pref_text += f"需要避开{'、'.join(allergies)}；"

    if any(word in text for word in ("高血压", "血压")):
        answer = (
            "高血压人群的饮食重点是限盐和增加钾、钙、镁的摄入。\n\n"
            "• 每天食盐不超过 5 克，少碰腌菜、火腿、方便面和重口味酱料；\n"
            "• 多吃新鲜蔬菜、低脂奶、豆制品，适量香蕉、菠菜等富钾食物；\n"
            "• 烹调以蒸、煮、炖为主，川湘菜可以做少油少盐版；\n"
            "• 如果正在服用降压药，不要用饮食替代药物。"
        )
    elif any(word in text for word in ("糖尿病", "血糖", "控糖")):
        answer = (
            "控糖的关键是主食质量和进食顺序，而不是完全不吃主食。\n\n"
            "• 主食选燕麦、糙米、藜麦、荞麦，白米白面减半；\n"
            "• 每餐先吃蔬菜，再吃蛋白质，最后吃主食；\n"
            "• 水果每天约 200 克，放在两餐之间，不喝果汁；\n"
            "• 饭后散步 15 分钟，有助于降低餐后血糖峰值。"
        )
    elif any(word in text for word in ("尿酸", "痛风")):
        answer = (
            "高尿酸人群要同时管住“嘌呤”和“果糖”。\n\n"
            "• 少吃动物内脏、浓肉汤、沙丁鱼、凤尾鱼、虾蟹；\n"
            "• 不喝啤酒和含糖饮料，每天饮水 2000 毫升以上；\n"
            "• 蛋白质优先选鸡蛋、牛奶、豆腐；\n"
            "• 急性痛风发作期请及时就医。"
        )
    elif any(word in text for word in ("减肥", "减脂", "体重", "瘦")):
        answer = (
            "减脂不需要挨饿，建议每天制造 300–500 kcal 的温和缺口。\n\n"
            "• 每餐一掌心优质蛋白、一拳主食、两拳蔬菜；\n"
            "• 优先选饱腹感强的燕麦、豆类、鸡蛋和瘦肉；\n"
            "• 少喝含糖饮料，零食换成无糖酸奶或一小把坚果；\n"
            "• 每周 2–3 次力量训练，比单纯节食更不容易反弹。"
        )
    elif any(word in text for word in ("火锅", "烧烤", "聚餐", "外食")):
        answer = (
            "聚餐不用有负担，关键是提前做一点取舍。\n\n"
            "• 先吃蔬菜和蛋白质，主食减半；\n"
            "• 火锅选清汤锅，蘸料用醋、蒜、葱代替麻酱和油碟；\n"
            "• 少喝含糖饮料和酒，多喝白水或无糖茶；\n"
            "• 偶尔一餐超标，下一餐正常吃即可，不需要补偿性节食。"
        )
    elif any(word in text for word in ("食谱", "吃什么", "推荐", "早餐", "午餐", "晚餐")):
        answer = (
            f"我会结合你的体检数据和口味来安排。{pref_text}\n\n"
            "可以这样搭一天：\n"
            "• 早餐：燕麦牛奶 + 水煮蛋 + 一小份水果；\n"
            "• 午餐：清蒸鸡腿 + 糙米饭 + 两份蔬菜；\n"
            "• 晚餐：豆腐菌菇汤 + 白灼虾/鸡胸肉 + 绿叶菜。\n\n"
            "在「智能食谱」里生成周计划后，每餐会有 3 个可替换选项，"
            "你可以按当天口味自由换。"
        )
    else:
        answer = (
            "我可以帮你做三件事：解读体检指标、按口味生成一周食谱、回答具体饮食问题。\n\n"
            f"你最近一次体检的情况是：{_report_brief(report)}。\n"
            + (f"需要关注：{'、'.join(issues)}。\n\n" if issues else "\n")
            + "你可以直接问我，例如“血压偏高早餐吃什么”“尿酸高能不能吃虾”"
            "“帮我搭一份减脂午餐”。"
        )

    return answer + "\n\n以上为饮食辅助建议，具体诊疗请遵医嘱。"


async def chat(message: str, report: Any, preferences: Any) -> str:
    docs = await retrieve_async(message)
    context = build_context(docs)
    if llm_client.settings.LLM_API_KEY:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"用户问题：{message}\n\n"
                    f"最近体检：{_report_brief(report)}\n\n"
                    f"相关知识：{context}"
                ),
            },
        ]
        result = await llm_client.chat(messages, temperature=0.7, max_tokens=1500)
        if result:
            return result
    return mock_chat(message, report, preferences)


async def analyze(report: Any) -> str:
    if llm_client.settings.LLM_API_KEY:
        issues = detect_issues(report)
        query = " ".join(["体检指标解读", "饮食调整"] + issues)
        docs = await retrieve_async(query)
        context = build_context(docs)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请分析以下体检指标，指出异常项、饮食调整方向和需要就医的情况，"
                    f"用中文分点回答：\n{_report_brief(report)}\n\n"
                    f"需要关注：{'、'.join(issues) or '暂无明显异常'}\n\n"
                    f"相关知识：{context}"
                ),
            },
        ]
        result = await llm_client.chat(messages, temperature=0.4, max_tokens=1500)
        if result:
            return result
    return mock_analysis(report)
