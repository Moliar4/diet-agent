"""ChromaDB 向量存储。

两种工作模式：

1. **云端模式**（配置了 ``CHROMA_HOST``）：用 httpx 直接调用 ChromaDB 的 REST API，
   不依赖 ``chromadb`` 包。这样 ARM 小规格 ECS 上不用编译 ``chroma-hnswlib``，
   后端镜像也不需要多装几百 MB 依赖。
2. **本地模式**（没配 ``CHROMA_HOST``）：用 ``chromadb.PersistentClient`` 落盘到
   ``CHROMA_PERSIST_DIR``，需要 ``pip install -r requirements-agent.txt``。

两者都不可用时 ``available`` 为 False，RAG 引擎自动退回内置关键词检索，
保证没有 Key / 没有向量库的环境也能开箱即跑。
"""

import logging
import uuid
from typing import Any, Dict, List, Optional

import httpx

from . import llm_client
from .config import settings

logger = logging.getLogger(__name__)

try:
    import chromadb

    CHROMA_AVAILABLE = True
except ImportError:  # pragma: no cover - 取决于本地是否安装可选依赖
    chromadb = None
    CHROMA_AVAILABLE = False


class ChromaHttpClient:
    """ChromaDB 0.5.x REST API 的最小客户端（add / upsert / query / count）。

    只覆盖项目用到的几个接口，避免为了一个客户端把整个 chromadb 依赖装进镜像。
    API 路径参考 https://docs.trychroma.com/reference/api 的 v1 定义。
    """

    def __init__(
        self,
        host: str,
        port: int,
        collection_name: str,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        base = f"http://{host}:{port}/api/v1"
        self._client = httpx.AsyncClient(base_url=base, timeout=15, transport=transport)
        self._collection_name = collection_name
        self._collection_id: Optional[str] = None

    async def close(self) -> None:
        await self._client.aclose()

    async def _ensure_collection(self, space: str = "cosine") -> str:
        if self._collection_id:
            return self._collection_id
        response = await self._client.post(
            "/collections",
            json={
                "name": self._collection_name,
                "metadata": {"hnsw:space": space},
                "get_or_create": True,
            },
        )
        response.raise_for_status()
        payload = response.json()
        self._collection_id = payload.get("id")
        if not self._collection_id:
            raise RuntimeError(f"ChromaDB 返回的集合信息缺少 id: {payload}")
        logger.info("已连接云端 ChromaDB 集合 %s（id=%s）", self._collection_name, self._collection_id)
        return self._collection_id

    async def drop_collection(self) -> bool:
        """删除集合（重建索引前用）。集合不存在时返回 False。"""
        try:
            response = await self._client.delete(f"/collections/{self._collection_name}")
            self._collection_id = None
            return response.status_code < 400
        except httpx.HTTPError as exc:
            logger.warning("删除集合失败：%s", exc)
            return False

    async def count(self) -> int:
        collection_id = await self._ensure_collection()
        response = await self._client.get(f"/collections/{collection_id}/count")
        response.raise_for_status()
        payload = response.json()
        # Chroma 0.5.x 直接返回数字；兼容个别版本返回 {"count": n}
        if isinstance(payload, dict):
            return int(payload.get("count") or 0)
        return int(payload or 0)

    async def upsert(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        collection_id = await self._ensure_collection()
        response = await self._client.post(
            f"/collections/{collection_id}/upsert",
            json={
                "ids": ids,
                "documents": documents,
                "embeddings": embeddings,
                "metadatas": metadatas,
            },
        )
        response.raise_for_status()

    async def query(
        self,
        embedding: List[float],
        top_k: int,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        collection_id = await self._ensure_collection()
        body: Dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            body["where"] = where
        response = await self._client.post(f"/collections/{collection_id}/query", json=body)
        response.raise_for_status()
        return response.json()


class VectorStore:
    def __init__(self) -> None:
        self._client = None
        self._collection = None
        self._remote: Optional[ChromaHttpClient] = None

    @property
    def available(self) -> bool:
        has_key = bool(settings.EMBEDDING_API_KEY or settings.LLM_API_KEY)
        if not has_key:
            return False
        # 云端模式只要配了地址即可（走 httpx，不需要装 chromadb）
        if settings.CHROMA_HOST:
            return True
        return CHROMA_AVAILABLE

    @property
    def mode(self) -> str:
        if settings.CHROMA_HOST:
            return f"chromadb-http({settings.CHROMA_HOST}:{settings.CHROMA_PORT})"
        return "chromadb-local" if CHROMA_AVAILABLE else "keyword"

    def _remote_client(self) -> ChromaHttpClient:
        if self._remote is None:
            self._remote = ChromaHttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
                collection_name=settings.CHROMA_COLLECTION_NAME,
            )
        return self._remote

    def _ensure_collection(self):
        if not CHROMA_AVAILABLE:
            raise RuntimeError("未安装 chromadb，请先 pip install -r requirements-agent.txt")
        if self._collection is None:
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
        metadatas = metadatas or [{} for _ in documents]

        if settings.CHROMA_HOST:
            await self._remote_client().upsert(ids, documents, embeddings, metadatas)
            return ids
        collection = self._ensure_collection()
        collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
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
            if settings.CHROMA_HOST:
                results = await self._remote_client().query(
                    embeddings[0], top_k, filter_dict
                )
            else:
                collection = self._ensure_collection()
                results = collection.query(
                    query_embeddings=[embeddings[0]],
                    n_results=top_k,
                    where=filter_dict,
                    include=["documents", "metadatas", "distances"],
                )
        except Exception as exc:  # 向量库未建索引 / 版本差异 / 网络抖动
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

    async def get_count(self) -> int:
        """集合里的条目数；云端模式走 HTTP，本地模式走 chromadb。"""
        if settings.CHROMA_HOST:
            try:
                return await self._remote_client().count()
            except Exception as exc:
                logger.warning("读取云端集合条目数失败：%s", exc)
                return 0
        if not CHROMA_AVAILABLE:
            return 0
        try:
            return self._ensure_collection().count()
        except Exception:
            return 0

    async def drop_collection(self) -> bool:
        """重建索引前清空集合（仅云端模式实现；本地模式请手删 .chroma 目录）。"""
        if settings.CHROMA_HOST:
            return await self._remote_client().drop_collection()
        return False


vector_store = VectorStore()
