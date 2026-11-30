"""LangGraph 营养师 Agent。

流程与 10.pdf 一致：

    classify_request
        ├─ meal_plan      → 检索 + 生成 7 天食谱 + 购物清单
        ├─ health_analysis→ 检索 + 解读体检报告
        └─ chat           → 检索 + 回答饮食问题
    → build_prompt → call_llm → parse_output → finalize

本地没有安装 langgraph / langchain 时，``_SequentialGraph`` 会按完全相同的节点
顺序执行，因此项目开箱即可运行；安装可选依赖后自动使用真正的 ``StateGraph``。
"""

import inspect
import json
import logging
import re
import warnings
from typing import Any, Callable, Dict, List, Optional

from ..food_portions import estimate_items
from ..prompts.templates import (
    SYSTEM_PROMPT,
    build_analysis_prompt,
    build_chat_prompt,
    build_meal_plan_prompt,
)
from ..state import AgentState

logger = logging.getLogger(__name__)

# LangGraph 0.3 导入时会发一条与业务无关的弃用提醒，避免污染后端启动日志
try:
    from langchain_core._api.deprecation import LangChainPendingDeprecationWarning

    warnings.filterwarnings("ignore", category=LangChainPendingDeprecationWarning)
except ImportError:  # 没安装可选依赖时忽略
    pass

try:  # 可选依赖：没装也能跑，安装后自动启用 LangGraph
    from langgraph.graph import END, StateGraph

    LANGGRAPH_AVAILABLE = True
except ImportError:  # pragma: no cover - 取决于本地环境
    END = "__end__"
    StateGraph = None
    LANGGRAPH_AVAILABLE = False

WEEK_DAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
MEAL_TYPES = ["早餐", "午餐", "晚餐"]
REQUEST_TYPES = ("meal_plan", "health_analysis", "chat")

MEAL_PLAN_KEYWORDS = ("一周食谱", "周食谱", "7天", "七天", "生成食谱", "配餐", "周计划")
ANALYSIS_KEYWORDS = ("解读", "分析体检", "体检报告怎么样", "指标分析", "帮我看看报告")


def extract_json(text: str) -> Dict[str, Any]:
    """从 LLM 输出中尽量提取 JSON（兼容 ```json 代码块与前后说明文字）。"""
    if not text:
        return {}
    text = text.strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        pass

    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        try:
            data = json.loads(fenced.group(1).strip())
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            pass

    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            data = json.loads(text[start : end + 1])
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            pass
    return {}


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return default


def _as_list(value: Any) -> List[Any]:
    if isinstance(value, list):
        return value
    if value in (None, ""):
        return []
    return [value]


def _normalise_items(raw: Any) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for entry in _as_list(raw)[:12]:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or entry.get("ingredient") or "").strip()
        grams = _number(entry.get("grams") or entry.get("weight_g"))
        calories = _number(entry.get("calories") or entry.get("kcal"))
        if not name or grams <= 0 or calories <= 0:
            continue
        items.append(
            {
                "name": name[:30],
                "grams": int(round(min(grams, 2000))),
                "calories": int(round(min(calories, 2000))),
            }
        )
    return items


def _normalise_option(raw: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(raw, dict):
        return None
    name = str(raw.get("dish_name") or raw.get("name") or "").strip()
    items = _normalise_items(raw.get("items"))
    item_total = sum(item["calories"] for item in items)
    raw_calories = _number(raw.get("calories"))

    if 0 < item_total <= 3000:
        calories = item_total
    else:
        # items 缺失或异常时保留选项本身，稍后用确定性食材拆分补齐。
        calories = raw_calories
        items = []

    if not name or calories <= 0:
        return None

    calories = int(round(calories))
    if not items:
        items = estimate_items(name, calories)

    option = {
        "dish_name": name,
        "calories": calories,
        "protein": int(round(_number(raw.get("protein")))),
        "carbs": int(round(_number(raw.get("carbs")))),
        "fat": int(round(_number(raw.get("fat")))),
        "tags": [str(tag) for tag in _as_list(raw.get("tags")) if tag],
        "items": items,
    }
    # 具象化分量描述（大模型可能输出 portion_hint 或 portions 字段）
    portion_hint = str(raw.get("portion_hint") or "").strip()
    if not portion_hint:
        portions = raw.get("portions")
        if isinstance(portions, list) and portions:
            hint_parts = []
            for p in portions:
                if isinstance(p, dict):
                    desc = str(p.get("unit_label") or p.get("description") or "").strip()
                    if desc:
                        hint_parts.append(desc)
            portion_hint = "；".join(hint_parts)
    option["portion_hint"] = portion_hint
    return option


def _normalise_shopping(raw: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw, list):
        return []
    groups: List[Dict[str, Any]] = []
    for group in raw:
        if isinstance(group, str):
            groups.append(
                {"category": "其他", "items": [{"name": group, "amount": ""}]}
            )
            continue
        if not isinstance(group, dict):
            continue
        items = []
        for item in _as_list(group.get("items")):
            if isinstance(item, dict):
                name = str(item.get("name") or "").strip()
                if name:
                    items.append(
                        {"name": name, "amount": str(item.get("amount") or "")}
                    )
            elif item:
                items.append({"name": str(item), "amount": ""})
        if items:
            groups.append(
                {"category": str(group.get("category") or "其他"), "items": items}
            )
    return groups


def _normalise_goals(raw: Any, days: List[Dict[str, Any]]) -> Dict[str, int]:
    raw = raw if isinstance(raw, dict) else {}
    daily = _number(raw.get("daily_calories"))
    if daily <= 0:
        totals = []
        for day in days:
            total = 0
            for meal in day["meals"]:
                if meal["options"]:
                    total += meal["options"][0]["calories"]
            if total:
                totals.append(total)
        daily = sum(totals) / len(totals) if totals else 1500

    protein = _number(raw.get("protein_g"))
    carbs = _number(raw.get("carbs_g"))
    fat = _number(raw.get("fat_g"))
    if protein <= 0:
        protein = daily * 0.2 / 4
    if carbs <= 0:
        carbs = daily * 0.5 / 4
    if fat <= 0:
        fat = daily * 0.3 / 9
    return {
        "daily_calories": int(round(daily / 10) * 10),
        "protein_g": int(round(protein)),
        "carbs_g": int(round(carbs)),
        "fat_g": int(round(fat)),
    }


def normalise_plan(
    raw: Any,
    fallback_title: str = "",
    issues: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    """校验并规整 LLM 生成的食谱；结构不完整时返回 None，由回退食谱接管。"""
    if not isinstance(raw, dict):
        return None
    if isinstance(raw.get("plan"), dict):
        raw = raw["plan"]

    raw_days = raw.get("days")
    if not isinstance(raw_days, list) or len(raw_days) < 7:
        return None

    days: List[Dict[str, Any]] = []
    for day_index, raw_day in enumerate(raw_days[:7]):
        if not isinstance(raw_day, dict):
            return None
        raw_meals = raw_day.get("meals")
        if not isinstance(raw_meals, list) or len(raw_meals) < 3:
            return None

        meals = []
        for meal_index, raw_meal in enumerate(raw_meals[:3]):
            if not isinstance(raw_meal, dict):
                return None
            raw_options = raw_meal.get("options")
            if not isinstance(raw_options, list) or len(raw_options) < 3:
                return None
            options = []
            for raw_option in raw_options[:3]:
                option = _normalise_option(raw_option)
                if not option:
                    return None
                options.append(option)
            meal_type = str(raw_meal.get("meal_type") or MEAL_TYPES[meal_index])
            meals.append({"meal_type": meal_type, "options": options})

        day_name = str(raw_day.get("day") or WEEK_DAYS[day_index])
        days.append({"day": day_name, "meals": meals})

    summary = raw.get("health_summary")
    if isinstance(summary, str):
        summary = {"summary": summary, "issues": issues or []}
    elif not isinstance(summary, dict):
        summary = {"summary": "结合体检结果与口味偏好生成的均衡周食谱。", "issues": issues or []}
    else:
        summary = {
            "summary": str(summary.get("summary") or "结合体检结果与口味偏好生成的均衡周食谱。"),
            "issues": [str(item) for item in _as_list(summary.get("issues"))] or (issues or []),
        }

    shopping_list = _normalise_shopping(raw.get("shopping_list"))

    return {
        "title": str(raw.get("title") or fallback_title or "AI 智能周食谱"),
        "health_summary": summary,
        "nutrition_goals": _normalise_goals(raw.get("nutrition_goals"), days),
        "days": days,
        "shopping_list": shopping_list,
    }


class NutritionAgent:
    """可注入 LLM、检索器和回退函数的工作流。

    参数均为可调用对象，便于 backend 复用数据库上下文：
    - ``llm_chat(messages, temperature, max_tokens) -> str | None``
    - ``retrieve(query, top_k) -> list[dict]``
    - ``fallback_meal_plan() -> dict``
    - ``fallback_chat(message) -> str``
    - ``fallback_analysis() -> str``
    """

    def __init__(
        self,
        llm_chat: Optional[Callable[..., Any]] = None,
        retrieve: Optional[Callable[..., Any]] = None,
        fallback_meal_plan: Optional[Callable[[], Any]] = None,
        fallback_chat: Optional[Callable[[str], Any]] = None,
        fallback_analysis: Optional[Callable[[], Any]] = None,
    ) -> None:
        self.llm_chat = llm_chat
        self.retrieve = retrieve
        self.fallback_meal_plan = fallback_meal_plan
        self.fallback_chat = fallback_chat
        self.fallback_analysis = fallback_analysis
        self._graph = self._build_graph()
        self.engine = "langgraph" if self._graph is not None else "sequential"

    # ------------------------------------------------------------------
    # LangGraph 构建
    # ------------------------------------------------------------------
    def _build_graph(self):
        if not LANGGRAPH_AVAILABLE:
            return None
        try:
            graph = StateGraph(AgentState)
            graph.add_node("classify_request", self._classify_request)
            graph.add_node("route_meal_plan", self._route_meal_plan)
            graph.add_node("route_analysis", self._route_analysis)
            graph.add_node("route_chat", self._route_chat)
            graph.add_node("retrieve_knowledge", self._retrieve_knowledge)
            graph.add_node("build_prompt", self._build_prompt)
            graph.add_node("call_llm", self._call_llm)
            graph.add_node("parse_output", self._parse_output)
            graph.add_node("finalize", self._finalize)

            graph.set_entry_point("classify_request")
            graph.add_conditional_edges(
                "classify_request",
                self._route_after_classify,
                {
                    "route_meal_plan": "route_meal_plan",
                    "route_analysis": "route_analysis",
                    "route_chat": "route_chat",
                },
            )
            for route_node in ("route_meal_plan", "route_analysis", "route_chat"):
                graph.add_edge(route_node, "retrieve_knowledge")
            graph.add_edge("retrieve_knowledge", "build_prompt")
            graph.add_edge("build_prompt", "call_llm")
            graph.add_edge("call_llm", "parse_output")
            graph.add_edge("parse_output", "finalize")
            graph.add_edge("finalize", END)
            return graph.compile()
        except Exception as exc:  # LangGraph 版本差异时退回顺序执行
            logger.warning("LangGraph 初始化失败，使用顺序执行器：%s", exc)
            return None

    # ------------------------------------------------------------------
    # 节点
    # ------------------------------------------------------------------
    async def _classify_request(self, state: AgentState) -> AgentState:
        request_type = state.get("request_type")
        if request_type not in REQUEST_TYPES:
            text = state.get("message") or ""
            if any(word in text for word in MEAL_PLAN_KEYWORDS):
                request_type = "meal_plan"
            elif any(word in text for word in ANALYSIS_KEYWORDS):
                request_type = "health_analysis"
            else:
                request_type = "chat"
        state["request_type"] = request_type
        return state

    def _route_after_classify(self, state: AgentState) -> str:
        return {
            "meal_plan": "route_meal_plan",
            "health_analysis": "route_analysis",
            "chat": "route_chat",
        }.get(state.get("request_type"), "route_chat")

    async def _route_meal_plan(self, state: AgentState) -> AgentState:
        preferences = state.get("preferences") or {}
        issues = state.get("issues") or []
        cuisines = " ".join(preferences.get("preferred_cuisines") or [])
        state["query"] = " ".join(
            part for part in ["营养食谱设计", " ".join(issues), cuisines] if part
        )
        return state

    async def _route_analysis(self, state: AgentState) -> AgentState:
        issues = state.get("issues") or []
        state["query"] = " ".join(["体检指标解读", "饮食调整", " ".join(issues)]).strip()
        return state

    async def _route_chat(self, state: AgentState) -> AgentState:
        issues = state.get("issues") or []
        state["query"] = " ".join(
            [state.get("message") or "", " ".join(issues)]
        ).strip()
        return state

    async def _retrieve_knowledge(self, state: AgentState) -> AgentState:
        documents: List[Dict[str, Any]] = []
        if self.retrieve:
            try:
                documents = await self._maybe_await(
                    self.retrieve(state.get("query") or "", 5)
                )
            except Exception as exc:  # 检索失败不阻断工作流
                logger.warning("RAG 检索失败：%s", exc)
        documents = [doc for doc in (documents or []) if isinstance(doc, dict)]
        state["documents"] = documents
        state["sources"] = [
            str(doc.get("title") or doc.get("category") or "")
            for doc in documents
            if doc.get("title") or doc.get("category")
        ]
        state["context"] = self._build_context(documents)
        return state

    @staticmethod
    def _build_context(documents: List[Dict[str, Any]]) -> str:
        if not documents:
            return "未检索到相关专业知识，请基于通用营养学回答。"
        parts = []
        for index, doc in enumerate(documents, 1):
            title = doc.get("title") or doc.get("category") or f"知识{index}"
            content = doc.get("content") or ""
            parts.append(f"【知识{index}】{title}\n{content}")
        return "\n\n".join(parts)

    async def _build_prompt(self, state: AgentState) -> AgentState:
        request_type = state.get("request_type") or "chat"
        user_info = state.get("user_info") or {}
        health_data = state.get("health_data") or {}
        preferences = state.get("preferences") or {}
        issues = state.get("issues") or []
        context = state.get("context") or ""

        if request_type == "meal_plan":
            prompt = build_meal_plan_prompt(
                user_info, health_data, preferences, issues, context,
                state.get("plan_name") or "",
            )
            state["temperature"] = 0.8
            state["max_tokens"] = 8192
        elif request_type == "health_analysis":
            prompt = build_analysis_prompt(
                user_info, health_data, preferences, issues, context
            )
            state["temperature"] = 0.4
            state["max_tokens"] = 2048
        else:
            prompt = build_chat_prompt(
                state.get("message") or "", user_info, health_data,
                preferences, issues, context,
            )
            state["temperature"] = 0.7
            state["max_tokens"] = 2048

        state["prompt"] = prompt
        state["messages"] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        return state

    async def _call_llm(self, state: AgentState) -> AgentState:
        output = None
        if self.llm_chat:
            try:
                output = await self._maybe_await(
                    self.llm_chat(
                        state.get("messages") or [],
                        temperature=state.get("temperature", 0.7),
                        max_tokens=state.get("max_tokens", 2048),
                    )
                )
            except Exception as exc:
                logger.warning("LLM 调用失败，使用内置回退：%s", exc)
        output = output.strip() if isinstance(output, str) else None
        state["llm_output"] = output
        state["used_llm"] = bool(output)
        return state

    async def _parse_output(self, state: AgentState) -> AgentState:
        request_type = state.get("request_type")
        output = state.get("llm_output") or ""
        if request_type == "meal_plan":
            plan = normalise_plan(
                extract_json(output),
                state.get("plan_name") or "",
                state.get("issues") or [],
            )
            state["plan"] = plan
            if plan is None:
                state["error"] = "LLM 输出无法解析为完整食谱，已使用内置食谱。"
        elif output:
            # 去掉偶发的 Markdown 代码块围栏
            cleaned = re.sub(r"^```(?:markdown|md|text)?\s*", "", output)
            cleaned = re.sub(r"\s*```$", "", cleaned).strip()
            if request_type == "health_analysis":
                state["analysis"] = cleaned
            else:
                state["reply"] = cleaned
        return state

    async def _finalize(self, state: AgentState) -> AgentState:
        request_type = state.get("request_type")

        if request_type == "meal_plan":
            if not state.get("plan") and self.fallback_meal_plan:
                plan = await self._maybe_await(self.fallback_meal_plan())
                state["plan"] = plan if isinstance(plan, dict) else None
            state["plan"] = state.get("plan") or {}
            state["reply"] = json.dumps(state["plan"], ensure_ascii=False)
        elif request_type == "health_analysis":
            if not state.get("analysis") and self.fallback_analysis:
                state["analysis"] = str(
                    await self._maybe_await(self.fallback_analysis()) or ""
                )
            state["analysis"] = state.get("analysis") or "暂时无法解读体检报告。"
            state["reply"] = state["analysis"]
        else:
            if not state.get("reply") and self.fallback_chat:
                state["reply"] = str(
                    await self._maybe_await(
                        self.fallback_chat(state.get("message") or "")
                    )
                    or ""
                )
            state["reply"] = state.get("reply") or "我暂时无法回答这个问题，请稍后再试。"
        return state

    # ------------------------------------------------------------------
    # 无 LangGraph 时的顺序执行器（节点顺序与图完全一致）
    # ------------------------------------------------------------------
    async def _run_sequential(self, state: AgentState) -> AgentState:
        state = await self._classify_request(state)
        route = self._route_after_classify(state)
        if route == "route_meal_plan":
            state = await self._route_meal_plan(state)
        elif route == "route_analysis":
            state = await self._route_analysis(state)
        else:
            state = await self._route_chat(state)
        state = await self._retrieve_knowledge(state)
        state = await self._build_prompt(state)
        state = await self._call_llm(state)
        state = await self._parse_output(state)
        return await self._finalize(state)

    @staticmethod
    async def _maybe_await(value: Any) -> Any:
        if inspect.isawaitable(value):
            return await value
        return value

    async def ainvoke(self, state: AgentState) -> AgentState:
        if self._graph is not None:
            try:
                return await self._graph.ainvoke(state)
            except Exception as exc:  # 运行时异常也回退，保证接口可用
                logger.warning("LangGraph 执行失败，改用顺序执行器：%s", exc)
        return await self._run_sequential(state)

    # ------------------------------------------------------------------
    # 对外入口
    # ------------------------------------------------------------------
    async def generate_meal_plan(
        self,
        user_info: Dict[str, Any],
        health_data: Dict[str, Any],
        preferences: Dict[str, Any],
        issues: List[str],
        plan_name: str = "",
    ) -> Dict[str, Any]:
        state: AgentState = {
            "request_type": "meal_plan",
            "message": "生成一周食谱",
            "plan_name": plan_name,
            "user_info": user_info,
            "health_data": health_data,
            "preferences": preferences,
            "issues": issues,
        }
        result = await self.ainvoke(state)
        return {
            "plan": result.get("plan") or {},
            "sources": result.get("sources") or [],
            "used_llm": bool(result.get("used_llm")),
            "engine": self.engine,
            "error": result.get("error") or "",
        }

    async def chat(
        self,
        message: str,
        user_info: Dict[str, Any],
        health_data: Dict[str, Any],
        preferences: Dict[str, Any],
        issues: List[str],
    ) -> Dict[str, Any]:
        state: AgentState = {
            "request_type": "chat",
            "message": message,
            "user_info": user_info,
            "health_data": health_data,
            "preferences": preferences,
            "issues": issues,
        }
        result = await self.ainvoke(state)
        return {
            "reply": result.get("reply") or "",
            "sources": result.get("sources") or [],
            "used_llm": bool(result.get("used_llm")),
            "engine": self.engine,
        }

    async def analyze(
        self,
        user_info: Dict[str, Any],
        health_data: Dict[str, Any],
        preferences: Dict[str, Any],
        issues: List[str],
    ) -> Dict[str, Any]:
        state: AgentState = {
            "request_type": "health_analysis",
            "message": "请解读我的体检报告",
            "user_info": user_info,
            "health_data": health_data,
            "preferences": preferences,
            "issues": issues,
        }
        result = await self.ainvoke(state)
        return {
            "analysis": result.get("analysis") or "",
            "sources": result.get("sources") or [],
            "used_llm": bool(result.get("used_llm")),
            "engine": self.engine,
        }
