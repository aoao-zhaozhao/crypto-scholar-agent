# ═══════════════════════════════════════════════════════════════
# FastGPT 迁移方案
# ═══════════════════════════════════════════════════════════════
#
# FastGPT (github.com/labring/FastGPT) 的知识库文档解析能力优于 Dify，
# 尤其适合扫描版国密标准 PDF（带 OCR、LaTeX/表格保留）。
# 建议迁移策略：FastGPT 做知识库 → Dify 做 Agent 编排。
#
# ═══════════════════════════════════════════════════════════════

import httpx
from pathlib import Path
from typing import Optional
from src.config import PROCESSED_DIR


class FastGPTClient:
    """FastGPT OpenAPI 客户端。

    参考: https://doc.fastgpt.cn/docs/api/openapi
    """

    def __init__(self, base_url: str, api_key: str) -> None:
        self.base = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        self._client = httpx.Client(timeout=60)

    # ── 知识库 CRUD ───────────────────────────────────────

    def create_kb(self, name: str, tags: list[str] | None = None) -> dict:
        """创建知识库。POST /api/core/kb/create"""
        r = self._client.post(
            f"{self.base}/api/core/kb/create",
            headers=self.headers,
            json={"name": name, "tags": tags or []},
        )
        r.raise_for_status()
        return r.json()

    def list_kbs(self) -> dict:
        """列出所有知识库。GET /api/core/kb/list"""
        r = self._client.get(f"{self.base}/api/core/kb/list", headers=self.headers)
        r.raise_for_status()
        return r.json()

    # ── 文档上传 ──────────────────────────────────────────

    def upload_doc(self, kb_id: str, file_path: Path) -> dict:
        """上传文档到知识库。POST /api/core/kb/{kb_id}/data/insert

        FastGPT 支持直接上传 PDF/Word/Markdown/CSV 等格式，
        内置 OCR 扫描件解析、LaTeX 公式保留、表格识别。
        """
        with open(file_path, "rb") as f:
            r = self._client.post(
                f"{self.base}/api/core/kb/{kb_id}/data/insert",
                headers={"Authorization": self.headers["Authorization"]},
                files={"file": (file_path.name, f)},
                data={"mode": "auto"},  # auto = 自动检测分块策略
            )
        r.raise_for_status()
        return r.json()

    # ── Chat / Agent ───────────────────────────────────────

    def chat(self, kb_id: str, question: str, history: list[dict] | None = None) -> dict:
        """知识库问答。POST /api/v1/chat/completions（OpenAI 兼容格式）"""
        messages = history or []
        messages.append({"role": "user", "content": question})

        r = self._client.post(
            f"{self.base}/api/v1/chat/completions",
            headers=self.headers,
            json={
                "model": "kb",
                "messages": messages,
                "kb_id": kb_id,
                "stream": False,
            },
        )
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self._client.close()


# ═══════════════════════════════════════════════════════════════
# Dify vs FastGPT 对比决策指南
# ═══════════════════════════════════════════════════════════════

PLATFORM_GUIDE = """
## Dify vs FastGPT 选择指南

### 场景 1: 你的语料以 PDF 标准文档为主
→ 推荐 FastGPT
   - 内置 OCR：扫描版国密标准、老论文扫描件直接识别
   - LaTeX 保留：密码学公式不丢失
   - 表格识别：标准参数对比表准确提取

### 场景 2: 你需要复杂 Agent 行为编排
→ 推荐 Dify
   - Function Calling + ReAct 双 Agent 模式
   - 50+ 内置工具（网络搜索、代码执行等）
   - 可视化工流 Workflow 画布

### 场景 3: 最佳实践（本项目采用）
→ FastGPT 做知识库引擎 + Dify 做 Agent 编排
   - FastGPT 处理文档解析、混合检索、Rerank
   - Dify 处理 Agent 推理、工具调用、API 暴露
   - 之间通过 REST API 桥接

### API 兼容性
- Dify:  `/v1/chat-messages`  (自有格式)
- FastGPT: `/api/v1/chat/completions`  (OpenAI 兼容格式)
- 两者都支持知识库 CRUD API
- 两者都不支持通过 API 创建 Agent 工作流（必须用 Web UI）
"""

if __name__ == "__main__":
    print(PLATFORM_GUIDE)
