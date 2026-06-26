"""一键部署脚本 —— 安装依赖、下载语料、解析文档、构建知识库。

用法:
  python scripts/setup.py              # 完整部署
  python scripts/setup.py --skip-dl    # 跳过下载（已有语料）
  python scripts/setup.py --init-only  # 仅安装依赖
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd: list[str], desc: str = "") -> bool:
    """执行命令，返回是否成功。"""
    print(f"\n{'─'*50}")
    print(f"  {desc or ' '.join(cmd)}")
    print(f"{'─'*50}")
    result = subprocess.run(cmd, cwd=str(ROOT))
    return result.returncode == 0


def setup() -> None:
    parser = argparse.ArgumentParser(description="CryptoScholar 一键部署")
    parser.add_argument("--skip-dl", action="store_true", help="跳过语料下载")
    parser.add_argument("--init-only", action="store_true", help="仅安装依赖")
    args = parser.parse_args()

    print("=" * 60)
    print("   🔐 CryptoScholar Agent 一键部署")
    print("=" * 60)

    # Step 1: 安装依赖
    print("\n📦 [1/5] 安装 Python 依赖 ...")
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
        "安装依赖")

    # Step 2: 创建 .env（如果不存在）
    env_path = ROOT / ".env"
    if not env_path.exists():
        print("\n⚙️  [2/5] 创建 .env 配置文件 ...")
        env_example = ROOT / ".env.example"
        if env_example.exists():
            env_path.write_text(env_example.read_text(encoding="utf-8"))
            print("   ⚠️ 请编辑 .env 填入您的 API Key")
        else:
            print("   ❌ .env.example 不存在")
    else:
        print("\n⚙️  [2/5] .env 已存在，跳过")

    if args.init_only:
        print("\n✅ 依赖安装完成！请编辑 .env 配置 API Key 后重新运行。")
        return

    # Step 3: 下载语料
    if not args.skip_dl:
        print("\n📥 [3/5] 下载密码学语料 ...")
        run([sys.executable, "scripts/download_corpus.py", "--download"],
            "下载语料（可能需要几分钟）")
    else:
        print("\n📥 [3/5] 跳过下载（--skip-dl）")

    # Step 4: 解析文档
    print("\n📝 [4/5] 解析 & 分块文档 ...")
    run([sys.executable, "scripts/parse_docs.py"],
        "解析文档")

    # Step 5: 构建知识库
    print("\n🧠 [5/5] 构建 LightRAG 知识库 ...")
    run([sys.executable, "main.py", "ingest"],
        "导入语料到知识库")

    print("\n" + "=" * 60)
    print("   ✅ 部署完成！")
    print("=" * 60)
    print("""
  快速开始:
    python main.py query  "你的密码学问题"
    python main.py chat    # 交互式对话
    python main.py stats   # 查看知识库统计

  导入 Dify:
    1. 注册 https://cloud.dify.ai
    2. 导入 dify/crypto-scholar-workflow.yml
    3. 绑定知识库（通过 Dify API 或 UI 上传语料）

  运行测试:
    python tests/test_agent.py
""")


if __name__ == "__main__":
    setup()
