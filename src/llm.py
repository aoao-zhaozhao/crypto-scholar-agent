"""LLM & Embedding 适配层 —— 封装 OpenAI 兼容接口供 LightRAG 使用。

LLM: DeepSeek / Qwen / OpenAI / 本地 vLLM / Ollama 等任意 OpenAI 兼容后端
Embedding: 优先本地 sentence-transformers (BGE-M3)，备选 API
"""

from __future__ import annotations

import os
from openai import AsyncOpenAI

from src.config import (
    LLM_BASE_URL,
    LLM_API_KEY,
    LLM_MODEL,
    EMBEDDING_BASE_URL,
    EMBEDDING_API_KEY,
    EMBEDDING_MODEL,
)


# ═══════════════════════════════════════════════════════════════
# AsyncOpenAI 客户端（复用连接池）
# ═══════════════════════════════════════════════════════════════

_llm_client: AsyncOpenAI | None = None
_embed_client: AsyncOpenAI | None = None
_local_embed_model = None  # sentence-transformers 本地模型实例


def _get_llm_client() -> AsyncOpenAI:
    global _llm_client
    if _llm_client is None:
        _llm_client = AsyncOpenAI(
            base_url=LLM_BASE_URL,
            api_key=LLM_API_KEY,
        )
    return _llm_client


def _get_local_embed_model():
    """惰性加载本地 BGE 模型（优先使用国内镜像）。"""
    global _local_embed_model
    if _local_embed_model is None:
        try:
            # 国内用户通过 hf-mirror 加速下载
            if os.getenv("HF_ENDPOINT", ""):
                pass  # 尊重用户设置
            elif os.getenv("HF_MIRROR", "1") == "1":
                os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

            from sentence_transformers import SentenceTransformer
            model_name = os.getenv("LOCAL_EMBED_MODEL", "BAAI/bge-small-zh-v1.5")
            print(f"   📥 加载本地 Embedding 模型: {model_name} ...")
            _local_embed_model = SentenceTransformer(model_name)
            dim = _local_embed_model.get_sentence_embedding_dimension()
            os.environ.setdefault("EMBEDDING_DIM", str(dim))
            print(f"   ✅ Embedding 模型就绪 (维度: {dim})")
        except Exception as e:
            print(f"   ⚠️ sentence-transformers 不可用: {e}，回退到 API Embedding")
            return None
    return _local_embed_model


def _get_embed_client() -> AsyncOpenAI:
    global _embed_client
    if _embed_client is None:
        _embed_client = AsyncOpenAI(
            base_url=EMBEDDING_BASE_URL,
            api_key=EMBEDDING_API_KEY,
        )
    return _embed_client


# ═══════════════════════════════════════════════════════════════
# LightRAG 兼容函数签名
# ═══════════════════════════════════════════════════════════════

async def llm_complete(
    prompt: str,
    system_prompt: str | None = None,
    history_messages: list[dict] | None = None,
    **kwargs,
) -> str:
    """LightRAG LLM 回调 —— 返回纯文本补全结果。

    对 OpenAI 兼容 API，prompt 作为 user message。
    """
    messages: list[dict] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    if history_messages:
        messages.extend(history_messages)
    messages.append({"role": "user", "content": prompt})

    client = _get_llm_client()
    response = await client.chat.completions.create(
        model=os.getenv("LLM_MODEL", LLM_MODEL),
        messages=messages,
        temperature=kwargs.get("temperature", 0.1),
        max_tokens=kwargs.get("max_tokens", 2048),
    )
    return response.choices[0].message.content or ""


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """LightRAG Embedding 回调 —— 优先本地 BGE，备选 API。

    LightRAG 内部预期返回 numpy array 或具有 .size 属性的对象。
    """
    import numpy as np

    local_model = _get_local_embed_model()
    if local_model is not None:
        # 本地 sentence-transformers（同步，通过 run_in_executor 避免阻塞事件循环）
        import asyncio
        loop = asyncio.get_running_loop()
        embeddings: np.ndarray = await loop.run_in_executor(
            None,
            lambda: local_model.encode(texts, normalize_embeddings=True)
        )
        return embeddings  # numpy ndarray

    # 回退：API Embedding
    client = _get_embed_client()
    response = await client.embeddings.create(
        model=os.getenv("EMBEDDING_MODEL", EMBEDDING_MODEL),
        input=texts,
    )
    # 返回 numpy array 以兼容 LightRAG 的 .size 检查
    return np.array([d.embedding for d in response.data], dtype=np.float32)
