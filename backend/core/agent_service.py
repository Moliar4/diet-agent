"""Agent 与 FastAPI 路由之间的适配层。

路由负责查数据库，Agent 包负责工作流；这里把 ORM 对象整理成 Agent 需要的
字典，并注入 LLM、RAG 检索与无 Key 时的确定性回退函数。
"""

from typing import Any, Dict, Optional

from agent.workflows.nutrition_agent import NutritionAgent

from . import llm_client, ocr_client, rag_engine
from .models import HealthReport, TastePreference, User
from .plan_generator import generate_plan
from .serializers import REPORT_FIELDS, preference_dict, user_dict


def health_data(report: Optional[HealthReport]) -> Dict[str, Any]:
    if not report:
        return {}
    return {field: getattr(report, field, None) for field in REPORT_FIELDS}


def user_info(user: User) -> Dict[str, Any]:
    return user_dict(user)


def preferences(pref: Optional[TastePreference]) -> Dict[str, Any]:
    return preference_dict(pref)


def _build_agent(
    user: User,
    report: Optional[HealthReport],
    pref: Optional[TastePreference],
    plan_name: str = "",
) -> NutritionAgent:
    return NutritionAgent(
        llm_chat=llm_client.chat,
        retrieve=rag_engine.retrieve_async,
        fallback_meal_plan=lambda: generate_plan(user, report, pref, plan_name),
        fallback_chat=lambda message: rag_engine.mock_chat(message, report, pref),
        fallback_analysis=lambda: rag_engine.mock_analysis(report),
    )


async def generate_meal_plan(
    user: User,
    report: Optional[HealthReport],
    pref: Optional[TastePreference],
    plan_name: Optional[str] = None,
) -> Dict[str, Any]:
    """运行 Agent 生成食谱；LLM 不可用时返回内置周食谱。"""
    agent = _build_agent(user, report, pref, plan_name or "")
    result = await agent.generate_meal_plan(
        user_info=user_info(user),
        health_data=health_data(report),
        preferences=preferences(pref),
        issues=rag_engine.detect_issues(report),
        plan_name=plan_name or "",
    )
    return result


async def chat(
    user: User,
    report: Optional[HealthReport],
    pref: Optional[TastePreference],
    message: str,
) -> Dict[str, Any]:
    agent = _build_agent(user, report, pref)
    result = await agent.chat(
        message=message,
        user_info=user_info(user),
        health_data=health_data(report),
        preferences=preferences(pref),
        issues=rag_engine.detect_issues(report),
    )
    result["issues"] = rag_engine.detect_issues(report)
    return result


async def analyze(
    user: User,
    report: Optional[HealthReport],
    pref: Optional[TastePreference],
) -> Dict[str, Any]:
    agent = _build_agent(user, report, pref)
    result = await agent.analyze(
        user_info=user_info(user),
        health_data=health_data(report),
        preferences=preferences(pref),
        issues=rag_engine.detect_issues(report),
    )
    result["issues"] = rag_engine.detect_issues(report)
    return result


def status() -> Dict[str, Any]:
    from agent.workflows.nutrition_agent import LANGGRAPH_AVAILABLE

    return {
        "langgraph_available": LANGGRAPH_AVAILABLE,
        "llm_configured": bool(llm_client.settings.LLM_API_KEY),
        "embedding_configured": bool(
            llm_client.settings.EMBEDDING_API_KEY or llm_client.settings.LLM_API_KEY
        ),
        "vision_model": llm_client.settings.VISION_MODEL or None,
        "ocr_configured": ocr_client.configured(),
        "vector_store": "chromadb" if rag_engine.vector_store.available else "keyword",
    }
