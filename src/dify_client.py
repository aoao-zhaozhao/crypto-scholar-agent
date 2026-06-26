"""Dify REST API 客户端 —— 知识库管理 & 运行时调用。

参考: https://docs.dify.ai/api-reference
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

import httpx

from src.config import DIFY_API_BASE, DIFY_API_KEY


# ═══════════════════════════════════════════════════════════════
# 基础客户端
# ═══════════════════════════════════════════════════════════════

class DifyClient:
    """Dify REST API 轻量封装。"""

    def __init__(self, base_url: str = DIFY_API_BASE, api_key: str = DIFY_API_KEY) -> None:
        self.base = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        self._client = httpx.Client(timeout=60)

    # ── 知识库 (Datasets) ─────────────────────────────────

    def create_dataset(self, name: str, description: str = "") -> dict:
        """创建空知识库。POST /datasets"""
        r = self._client.post(
            f"{self.base}/datasets",
            headers=self.headers,
            json={"name": name, "description": description},
        )
        if r.status_code == 401 and self.headers["Authorization"].startswith("Bearer app-"):
            raise PermissionError(
                "Dify 知识库 API 不能使用 app- 开头的应用 API Key。"
                "请在 Dify 的「知识库 / Knowledge」API 访问中创建知识库 API Key。"
            )
        r.raise_for_status()
        return r.json()

    def list_datasets(self, page: int = 1, limit: int = 20) -> dict:
        """列出知识库。GET /datasets"""
        r = self._client.get(
            f"{self.base}/datasets",
            headers=self.headers,
            params={"page": page, "limit": limit},
        )
        r.raise_for_status()
        return r.json()

    def delete_dataset(self, dataset_id: str) -> dict:
        """删除知识库。DELETE /datasets/{dataset_id}"""
        r = self._client.delete(f"{self.base}/datasets/{dataset_id}", headers=self.headers)
        r.raise_for_status()
        return r.json()

    # ── 文档上传 ───────────────────────────────────────────

    def upload_file(self, file_path: Path) -> dict:
        """上传文件（获取 upload_file_id）。POST /files/upload"""
        with open(file_path, "rb") as f:
            r = self._client.post(
                f"{self.base}/files/upload",
                headers={"Authorization": self.headers["Authorization"]},
                files={"file": (file_path.name, f, "text/plain")},
            )
        r.raise_for_status()
        return r.json()

    def create_document_by_file(
        self,
        dataset_id: str,
        file_path: Path,
        indexing_technique: str = "high_quality",
        process_rule: Optional[dict] = None,
    ) -> dict:
        """上传文档到知识库。POST /datasets/{id}/document/create-by-file"""
        upload_result = self.upload_file(file_path)
        upload_file_id = upload_result["id"]

        body = {
            "original_document_id": "",
            "indexing_technique": indexing_technique,
            "process_rule": process_rule or {"mode": "automatic"},
            "upload_file": {
                "id": upload_file_id,
                "name": file_path.name,
            },
        }
        r = self._client.post(
            f"{self.base}/datasets/{dataset_id}/document/create-by-file",
            headers=self.headers,
            json=body,
        )
        r.raise_for_status()
        return r.json()

    def get_document_indexing_status(self, dataset_id: str, batch: str) -> dict:
        """查询文档索引进度。"""
        r = self._client.get(
            f"{self.base}/datasets/{dataset_id}/documents/{batch}/indexing-status",
            headers=self.headers,
        )
        r.raise_for_status()
        return r.json()

    def wait_for_indexing(self, dataset_id: str, batch: str, poll_seconds: float = 3.0, max_wait: float = 300) -> str:
        """轮询直到索引完成。返回最终状态: completed | error。"""
        elapsed = 0.0
        while elapsed < max_wait:
            status = self.get_document_indexing_status(dataset_id, batch)
            state = status.get("data", [{}])[0].get("indexing_status", "waiting")
            if state in ("completed", "error", "paused"):
                return state
            time.sleep(poll_seconds)
            elapsed += poll_seconds
        return "timeout"

    # ── Chat / Agent 运行时 ────────────────────────────────

    def chat_message(
        self,
        query: str,
        user: str = "crypto-user",
        conversation_id: str = "",
        inputs: Optional[dict] = None,
        response_mode: str = "blocking",
    ) -> dict:
        """发送对话消息。POST /chat-messages"""
        body = {
            "inputs": inputs or {},
            "query": query,
            "response_mode": response_mode,
            "conversation_id": conversation_id,
            "user": user,
        }
        r = self._client.post(
            f"{self.base}/chat-messages",
            headers=self.headers,
            json=body,
        )
        r.raise_for_status()
        return r.json()

    def get_conversations(self, user: str = "crypto-user", limit: int = 20) -> dict:
        """获取会话列表。"""
        r = self._client.get(
            f"{self.base}/conversations",
            headers=self.headers,
            params={"user": user, "limit": limit},
        )
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self._client.close()


# ═══════════════════════════════════════════════════════════════
# 便捷函数：一键初始化密码学知识库
# ═══════════════════════════════════════════════════════════════

CRYPTO_DATASETS = [
    {
        "name": "密码学标准库",
        "description": "RFC、NIST FIPS/SP、GM/T 国密等密码学标准文档",
        "dirs": ["standards", "rfcs"],  # processed 子目录
    },
    {
        "name": "密码学论文库",
        "description": "密码学经典论文：AES、SHA-3、DH、RSA、ZK 等",
        "dir": "papers",
    },
]


def bootstrap_datasets(client: DifyClient, processed_dir: Path) -> dict[str, str]:
    """批量创建知识库并上传已处理好的文档。

    返回: {dataset_name: dataset_id}
    """
    created: dict[str, str] = {}

    for ds_cfg in CRYPTO_DATASETS:
        name = ds_cfg["name"]
        print(f"📚 创建知识库: {name}  ...", end=" ")
        try:
            ds = client.create_dataset(name, ds_cfg["description"])
            ds_id = ds["id"]
            print(f"✅ {ds_id}")
        except httpx.HTTPStatusError as exc:
            # 已存在则列出后复用
            if exc.response.status_code == 409:
                existing = client.list_datasets()
                for d in existing.get("data", []):
                    if d["name"] == name:
                        ds_id = d["id"]
                        print(f"♻️  已存在 {ds_id}")
                        break
                else:
                    raise
            else:
                raise

        created[name] = ds_id

        # 上传该知识库下的文档。兼容旧配置 dir，也支持多个 processed 子目录。
        doc_dirs = ds_cfg["dirs"] if "dirs" in ds_cfg else [ds_cfg["dir"]]
        for doc_dir_name in doc_dirs:
            doc_dir = processed_dir / doc_dir_name
            if not doc_dir.exists():
                print(f"   ⚠️ 跳过 {doc_dir_name}: 目录不存在")
                continue

            for txt_file in sorted(doc_dir.glob("*.md")):
                print(f"   📄 上传 [{doc_dir_name}] {txt_file.name} ...", end=" ")
                try:
                    result = client.create_document_by_file(ds_id, txt_file)
                    batch = result.get("document", {}).get("batch", "")
                    state = client.wait_for_indexing(ds_id, batch)
                    print(f"{'✅' if state == 'completed' else '❌' + state}")
                except Exception as exc:
                    print(f"❌ {exc}")

    return created
