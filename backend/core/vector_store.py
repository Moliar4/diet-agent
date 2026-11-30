"""ChromaDB 向量存储（可选）。

没有安装 chromadb 或没有配置 Embedding Key 时，``available`` 为 False，
RAG 引擎会自动退回内置关键词检索，保证本地开箱可跑。
"""

import logging
import uuid
from typing import Any, Dict, List, Optional

from . import llm_client
from .config import settings

logger = logging.getLogger(__name__)

try:
    import chromadb

    CHROMA_AVAILABLE = True
except ImportError:  # pragma: no cover - 取决于本地是否安装可选依赖
    chromadb = None
    CHROMA_AVAILABLE = False


class VectorStore:
    def __init__(self) -> None:
        self._client = None
        self._collection = None

    @property
    def available(self) -> bool:
        has_key = bool(settings.EMBEDDING_API_KEY or settings.LLM_API_KEY)
        return CHROMA_AVAILABLE and has_key

    def _ensure_collection(self):
        if not CHROMA_AVAILABLE:
            raise RuntimeError("未安装 chromadb，请先 pip install -r requirements-agent.txt")
        if self._collection is None:
            # 云端模式：配置了 CHROMA_HOST 时用 HttpClient 连接远程 ChromaDB
            if settings.CHROMA_HOST:
                self._client = chromadb.HttpClient(
                    host=settings.CHROMA_HOST,
                    port=settings.CHROMA_PORT,
                )
                logger.info(
                    "连接云端 ChromaDB: %s:%s",
                    settings.CHROMA_HOST,
                    settings.CHROMA_PORT,
                )
            else:
                # 本地模式：PersistentClient 持久化到磁盘
                self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
            self._collection = self._client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    async def add_documents(
        self,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None,
    ) -> List[str]:
        if not documents:
            return []
        embeddings = await llm_client.embed(documents)
        if embeddings is None:
            raise RuntimeError("Embedding 接口不可用，请检查 EMBEDDING_API_KEY / LLM_API_KEY")
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in documents]
        collection = self._ensure_collection()
        collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas or [{} for _ in documents],
            ids=ids,
        )
        return ids

    async def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        if not self.available or not query:
            return []
        top_k = top_k or settings.TOP_K
        embeddings = await llm_client.embed([query])
        if not embeddings:
            return []
        try:
            collection = self._ensure_collection()
            results = collection.query(
                query_embeddings=[embeddings[0]],
                n_results=top_k,
                where=filter_dict,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:  # 向量库未建索引 / 版本差异
            logger.warning("ChromaDB 检索失败，退回关键词检索：%s", exc)
            return []

        docs: List[Dict[str, Any]] = []
        documents = (results or {}).get("documents") or [[]]
        metadatas = (results or {}).get("metadatas") or [[]]
        distances = (results or {}).get("distances") or [[]]
        for index, content in enumerate(documents[0] or []):
            metadata = metadatas[0][index] if metadatas and metadatas[0] else {}
            distance = distances[0][index] if distances and distances[0] else 0
            docs.append(
                {
                    "content": content,
                    "title": (metadata or {}).get("title"),
                    "category": (metadata or {}).get("category"),
                    "tags": (metadata or {}).get("tags") or [],
                    "source": (metadata or {}).get("source"),
                    "score": round(1 - float(distance), 4),
                }
            )
        return docs

    def get_count(self) -> int:
        if not CHROMA_AVAILABLE:
            return 0
        try:
            return self._ensure_collection().count()
        except Exception:
            return 0


vector_store = VectorStore()
