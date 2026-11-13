"""Agent 工作流状态。

字段与 10.pdf 的流程图一致：请求类型 → 用户 / 报告 / 偏好 → RAG → Prompt →
LLM → 结构化输出 → 保存 / 返回。
"""

from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    # 请求
    request_type: str  # meal_plan / health_analysis / chat
    message: str
    plan_name: str

    # 用户上下文
    user_info: Dict[str, Any]
    health_data: Dict[str, Any]
    preferences: Dict[str, Any]
    issues: List[str]

    # RAG
    query: str
    documents: List[Dict[str, Any]]
    context: str
    sources: List[str]

    # LLM
    prompt: str
    messages: List[Dict[str, str]]
    temperature: float
    max_tokens: int
    llm_output: Optional[str]
    used_llm: bool

    # 结果
    reply: str
    analysis: str
    plan: Optional[Dict[str, Any]]
    error: str
