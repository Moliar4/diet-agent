from typing import Optional

import httpx

from .config import settings


async def chat(
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> Optional[str]:
    """调用 OpenAI 兼容接口；未配置 Key 或调用失败时返回 None。"""
    if not settings.LLM_API_KEY:
        return None

    url = f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        return body["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError):
        return None


async def chat_vision(
    messages: list[dict],
    temperature: float = 0.2,
) -> Optional[str]:
    """调用 OpenAI 兼容的视觉模型；未配置 VISION_MODEL 或失败时返回 None。"""
    if not settings.LLM_API_KEY or not settings.VISION_MODEL:
        return None

    url = f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.VISION_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        return body["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, TypeError):
        return None


async def embed(texts: list[str]) -> Optional[list[list[float]]]:
    """调用 OpenAI 兼容的 Embedding 接口；未配置 Key 时返回 None。"""
    api_key = settings.EMBEDDING_API_KEY or settings.LLM_API_KEY
    if not api_key or not texts:
        return None

    base_url = settings.EMBEDDING_BASE_URL or settings.LLM_BASE_URL
    url = f"{base_url.rstrip('/')}/embeddings"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {"model": settings.EMBEDDING_MODEL, "input": texts}

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        return [item["embedding"] for item in body["data"]]
    except (httpx.HTTPError, KeyError, TypeError):
        return None
