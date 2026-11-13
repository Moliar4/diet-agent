"""构建 ChromaDB 营养知识向量索引（可选）。

前置条件：
1. ``pip install -r requirements-agent.txt``
2. 在 ``backend/.env`` 中配置 ``EMBEDDING_API_KEY``（或复用 ``LLM_API_KEY``）

运行（在项目根目录）：
    python -m agent.knowledge_base.build_index

完成后 RAG 引擎会自动从关键词检索切换到向量检索；没有索引时仍可正常运行。
"""

import asyncio
import sys

from backend.core.config import settings
from backend.core.vector_store import vector_store
from backend.knowledge_base.init_data import KNOWLEDGE_DOCS


async def build() -> None:
    if not vector_store.available:
        print("向量索引未启用：请安装 chromadb，并配置 EMBEDDING_API_KEY 或 LLM_API_KEY。")
        print("当前仍可使用内置关键词检索，无需此步骤。")
        return

    existing = vector_store.get_count()
    if existing:
        print(f"向量集合 {settings.CHROMA_COLLECTION_NAME} 已有 {existing} 条文档，跳过。")
        print("如需重建，请先删除 .chroma 目录后重试。")
        return

    documents = [doc["content"] for doc in KNOWLEDGE_DOCS]
    metadatas = [
        {
            "title": doc["title"],
            "category": doc["category"],
            "tags": doc["tags"],
            "source": "内置营养知识库",
        }
        for doc in KNOWLEDGE_DOCS
    ]
    ids = [f"kb-{index:03d}" for index in range(len(KNOWLEDGE_DOCS))]
    await vector_store.add_documents(documents, metadatas=metadatas, ids=ids)
    print(f"已写入 {len(documents)} 条营养知识，集合：{settings.CHROMA_COLLECTION_NAME}")


if __name__ == "__main__":
    try:
        asyncio.run(build())
    except Exception as exc:  # 保持脚本失败可见
        print(f"构建失败：{exc}")
        sys.exit(1)
