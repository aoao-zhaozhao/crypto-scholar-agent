"""配置文件 —— 从 .env 加载环境变量。"""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


# ── Dify Cloud ──────────────────────────────────────────────
DIFY_API_BASE = os.getenv("DIFY_API_BASE", "https://cloud.dify.ai/v1")
DIFY_API_KEY = os.getenv("DIFY_API_KEY", "")


# ── LLM（本地原型 & LightRAG 验证用）─────────────────────────
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")


# ── Embedding ───────────────────────────────────────────────
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", LLM_BASE_URL)
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", LLM_API_KEY)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# ── HuggingFace（从环境变量读取，Windows 用户级已设置）──────
HF_HOME = os.getenv("HF_HOME", str(Path.home() / ".cache" / "huggingface"))


# ── 语料路径 ────────────────────────────────────────────────
CORPUS_DIR = PROJECT_ROOT / "corpus"
RFC_DIR = CORPUS_DIR / "rfcs"
NIST_DIR = CORPUS_DIR / "nist"
GMT_DIR = CORPUS_DIR / "gmt"
PAPERS_DIR = CORPUS_DIR / "papers"
PROCESSED_DIR = CORPUS_DIR / "processed"   # 解析后输出


# ── LightRAG 存储路径 ───────────────────────────────────────
RAG_STORAGE_DIR = PROJECT_ROOT / "data" / "rag_storage"
