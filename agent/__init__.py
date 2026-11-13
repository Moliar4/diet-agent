"""AI 营养师 Agent。

本包按 10.pdf 的 Agent 章节拆分：

- ``state.py``：LangGraph 状态定义
- ``prompts/``：系统提示词、食谱 / 解读 / 问答模板
- ``workflows/``：LangGraph 工作流；未安装 LangGraph 时使用同序回退执行器
- ``knowledge_base/``：可选 ChromaDB 向量索引构建脚本
"""

from .workflows.nutrition_agent import LANGGRAPH_AVAILABLE, NutritionAgent

__all__ = ["NutritionAgent", "LANGGRAPH_AVAILABLE"]
