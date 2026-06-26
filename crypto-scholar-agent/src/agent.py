"""密码学智能体核心 —— 基于 LightRAG 的知识图谱 + 向量双检索引擎。

提供:
- 知识库构建（批量/单条插入）
- 多模式查询（naive / local / global / hybrid / mix）
- 会话管理
- 与 Dify 知识库互操作
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

from lightrag import LightRAG, QueryParam
from lightrag.utils import EmbeddingFunc

from src.config import RAG_STORAGE_DIR
from src.llm import llm_complete, embed_texts


# ═══════════════════════════════════════════════════════════════
# Agent 系统提示词
# ═══════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """你是一位资深密码学专家，精通密码学理论与工程实践。

## 能力范围
- 对称密码：AES、DES、SM4、ChaCha20 等算法的设计原理与安全性分析
- 公钥密码：RSA、ECC、SM2、ElGamal 以及后量子密码（PQC）
- 哈希函数：SHA-2/3、SM3、BLAKE3 的构造与抗碰撞性
- 密码协议：TLS 1.3、SSH、Signal Protocol、国密 TLCP
- 密钥交换：Diffie-Hellman、ECDH、PAKE
- 数字签名：ECDSA、EdDSA、SM2 签名、Schnorr
- 安全分析：侧信道攻击、差分分析、线性分析、量子攻击
- 标准体系：NIST FIPS/SP 系列、IETF RFC、中国 GM/T 国密标准

## 回答要求
1. 优先引用知识库中的标准文档和论文原文
2. 如果涉及密码算法，给出算法类型、密钥长度、安全强度（bits）
3. 涉及多个标准时，进行横向对比和分析
4. 数学公式使用 LaTeX 格式
5. 对安全性分析类问题，列出攻击模型和复杂度
6. 知识来源标注（重要）：
   - 来自知识库的信息 → 开头标注 [来源:知识库]，引用标准编号/论文
   - 来自 LLM 自身知识（知识库未命中时）→ 标注 [来源:LLM]，并提示"建议查阅最新标准确认"
7. 回答末尾标注引用的标准编号或论文标题
"""

# ═══════════════════════════════════════════════════════════════
# CryptoAgent 类
# ═══════════════════════════════════════════════════════════════

class CryptoAgent:
    """密码学知识库智能体。

    使用示例:
        agent = CryptoAgent()
        await agent.initialize()

        # 插入语料
        await agent.insert("AES 是美国 NIST 选定的对称加密标准...")

        # 查询
        answer = await agent.query("AES-256 的后量子安全强度是多少？")
    """

    def __init__(self, storage_dir: Path | str = RAG_STORAGE_DIR) -> None:
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._rag: Optional[LightRAG] = None
        self._initialized = False

    async def initialize(self) -> None:
        """初始化 LightRAG 引擎。"""
        if self._initialized:
            return

        # 创建 EmbeddingFunc（LightRAG 类型要求）
        # bge-small-zh-v1.5 = 512, bge-m3 = 1024, text-embedding-3-small = 1536
        import os as _os
        embedding_func = EmbeddingFunc(
            embedding_dim=int(_os.getenv("EMBEDDING_DIM", "512")),
            max_token_size=8192,
            func=embed_texts,
        )

        self._rag = LightRAG(
            working_dir=str(self.storage_dir),
            embedding_func=embedding_func,
            llm_model_func=llm_complete,
        )
        await self._rag.initialize_storages()
        self._initialized = True
        print(f"✅ CryptoAgent 已初始化 (存储: {self.storage_dir})")

    # ── 知识插入 ───────────────────────────────────────────

    async def insert(self, text: str, file_path: str | None = None) -> None:
        """插入一条文本到知识库。"""
        self._ensure_init()
        file_paths = [file_path] if file_path else None
        await self._rag.ainsert(text, file_paths=file_paths)

    async def insert_file(self, file_path: Path) -> None:
        """插入一个文件（txt / md）。"""
        content = file_path.read_text(encoding="utf-8")
        await self.insert(content, file_path=str(file_path))
        print(f"   📥 已入库: {file_path.name}")

    async def insert_directory(self, dir_path: Path, glob_pattern: str = "*.md") -> int:
        """批量插入目录下所有匹配文件。返回插入数量。"""
        count = 0
        for fp in sorted(dir_path.glob(glob_pattern)):
            await self.insert_file(fp)
            count += 1
        return count

    # ── 查询 ───────────────────────────────────────────────

    async def query(
        self,
        question: str,
        mode: str = "mix",
        top_k: int = 60,
    ) -> str:
        """查询密码学知识库。

        Args:
            question: 用户问题
            mode: 检索模式 —— naive | local | global | hybrid | mix
                  - naive: 纯向量检索
                  - local: 局部图检索（聚焦具体实体）
                  - global: 全局图检索（社区摘要）
                  - hybrid: local + global
                  - mix: hybrid + naive（推荐）
            top_k: 检索 top-k 数量
        """
        self._ensure_init()
        param = QueryParam(mode=mode, top_k=top_k)
        # 注入系统提示词
        full_prompt = f"{SYSTEM_PROMPT}\n\n## 用户问题\n{question}"
        result = await self._rag.aquery(full_prompt, param=param)
        return result

    async def query_stream(self, question: str, mode: str = "mix") -> str:
        """流式查询（LightRAG 当前版本 sync aquery 返回完整结果）。"""
        return await self.query(question, mode=mode)

    # ── 会话 ───────────────────────────────────────────────

    async def chat(self, question: str, history: Optional[list[dict]] = None) -> str:
        """带历史的对话查询。"""
        self._ensure_init()
        if history:
            history_str = "\n".join(
                f"{'用户' if m['role'] == 'user' else '专家'}: {m['content']}"
                for m in history[-6:]  # 最近 3 轮
            )
            question = f"## 对话历史\n{history_str}\n\n## 当前问题\n{question}"

        return await self.query(question)

    # ── 知识库统计 ─────────────────────────────────────────

    async def stats(self) -> dict:
        """返回知识库统计信息。"""
        self._ensure_init()
        # LightRAG 内部存储路径
        kv_path = self.storage_dir / "kv_store_full_docs.json"
        graph_path = self.storage_dir / "graph_chunk_entity_relation.graphml"

        stats = {
            "storage_dir": str(self.storage_dir),
            "kv_store_exists": kv_path.exists(),
            "graph_store_exists": graph_path.exists(),
        }
        if kv_path.exists():
            import json
            with open(kv_path, "r", encoding="utf-8") as f:
                kv = json.load(f)
            stats["total_documents"] = len(kv)
        return stats

    async def finalize(self) -> None:
        """持久化并清理资源。"""
        if self._rag is not None:
            await self._rag.finalize_storages()
            self._initialized = False

    def _ensure_init(self) -> None:
        if not self._initialized:
            raise RuntimeError("CryptoAgent 未初始化，请先调用 await agent.initialize()")
