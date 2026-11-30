"""构建营养知识向量索引。

两种用法：

1. 云端 ChromaDB（推荐，服务器上执行，容器内已有 LLM Key）：
   docker exec diet-backend python -m agent.knowledge_base.build_index --rebuild

   连接地址由环境变量决定，容器里 compose 已配好：
   CHROMA_HOST=chromadb  CHROMA_PORT=8000  CHROMA_COLLECTION_NAME=nutrition_knowledge

2. 本地 ChromaDB（持久化到 .chroma）：
   pip install -r requirements-agent.txt
   python -m agent.knowledge_base.build_index

``--rebuild`` 会先删掉同名集合再重建，保证条目数、文案与代码里的
``KNOWLEDGE_DOCS`` 完全一致（不加这个参数时按固定 id upsert，只覆盖不清理残留）。
"""

import argparse
import asyncio
import sys

from backend.core.config import settings
from backend.core.vector_store import vector_store
from backend.knowledge_base.init_data import KNOWLEDGE_DOCS


async def build(rebuild: bool = False) -> None:
    print(f"向量模式：{vector_store.mode}")
    if not vector_store.available:
        print("向量索引未启用：请安装 chromadb，或配置 CHROMA_HOST，并配置 EMBEDDING_API_KEY / LLM_API_KEY。")
        print("当前仍可使用内置关键词检索，无需此步骤。")
        return

    if rebuild:
        dropped = await vector_store.drop_collection()
        print("已删除旧集合" if dropped else "旧集合不存在，直接新建")

    existing = await vector_store.get_count()
    if existing and not rebuild:
        print(f"集合 {settings.CHROMA_COLLECTION_NAME} 已有 {existing} 条，将按固定 id 覆盖更新。")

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

    total = await vector_store.get_count()
    print(f"已写入 {len(documents)} 条知识，集合当前 {total} 条：{settings.CHROMA_COLLECTION_NAME}")
    if total != len(KNOWLEDGE_DOCS):
        print("⚠️ 条目数与代码不一致，建议加 --rebuild 重跑一次。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建营养知识向量索引")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="先删除同名集合再重建（清理历史残留条目）",
    )
    args = parser.parse_args()
    try:
        asyncio.run(build(rebuild=args.rebuild))
    except Exception as exc:  # 保持脚本失败可见
        print(f"构建失败：{exc}")
        sys.exit(1)
