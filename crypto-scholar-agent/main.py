"""CryptoScholar Agent —— 密码学知识库智能体 CLI 入口。

用法:
  python main.py query "AES-256 的安全强度是多少？"
  python main.py ingest               # 批量导入语料
  python main.py stats                 # 查看知识库统计
  python main.py chat                  # 交互式对话
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.agent import CryptoAgent
from src.config import PROCESSED_DIR


console = Console()


async def cmd_query(agent: CryptoAgent, question: str, mode: str = "mix") -> None:
    """查询密码学知识库。"""
    with console.status("[bold green]检索中..."):
        answer = await agent.query(question, mode=mode)
    console.print(Panel(Markdown(answer), title="🔐 CryptoScholar", border_style="green"))


async def cmd_ingest(agent: CryptoAgent) -> None:
    """批量导入已处理好的语料。"""
    if not PROCESSED_DIR.exists():
        console.print("[red]❌ 未找到已处理语料，请先运行 scripts/parse_docs.py[/red]")
        return

    # 导入标准文档
    standards_dir = PROCESSED_DIR / "standards"
    if standards_dir.exists():
        console.print("[bold]📚 导入标准文档...[/bold]")
        n = await agent.insert_directory(standards_dir)
        console.print(f"   ✅ 已导入 {n} 个标准文档分块")

    # 导入论文
    papers_dir = PROCESSED_DIR / "papers"
    if papers_dir.exists():
        console.print("[bold]📄 导入论文...[/bold]")
        n = await agent.insert_directory(papers_dir)
        console.print(f"   ✅ 已导入 {n} 个论文分块")

    # 导入 RFC
    rfcs_dir = PROCESSED_DIR / "rfcs"
    if rfcs_dir.exists():
        console.print("[bold]📡 导入 RFC...[/bold]")
        n = await agent.insert_directory(rfcs_dir)
        console.print(f"   ✅ 已导入 {n} 个 RFC 分块")

    await agent.finalize()
    console.print("\n[bold green]✅ 语料导入完成！[/bold green]")


async def cmd_stats(agent: CryptoAgent) -> None:
    """查看知识库统计。"""
    stats = await agent.stats()
    console.print(Panel(
        f"存储路径: {stats['storage_dir']}\n"
        f"文档数:   {stats.get('total_documents', 'N/A')}\n"
        f"图谱:     {'✅' if stats.get('graph_store_exists') else '❌'}",
        title="📊 知识库统计",
        border_style="blue",
    ))


async def cmd_chat(agent: CryptoAgent) -> None:
    """交互式对话。"""
    console.print(Panel(
        "🔐 CryptoScholar 密码学智能体\n"
        "输入密码学问题获取专业回答\n"
        "输入 /exit 退出 | /stats 查看统计",
        border_style="green",
    ))

    history: list[dict] = []
    while True:
        try:
            question = console.input("\n[bold cyan]🧑 你:[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not question:
            continue
        if question.lower() in ("/exit", "/quit", "/q"):
            break
        if question.lower() == "/stats":
            await cmd_stats(agent)
            continue

        with console.status("[bold green]检索中..."):
            answer = await agent.chat(question, history=history)

        console.print()
        console.print(Panel(Markdown(answer), title="🔐 密码学专家", border_style="green"))

        # 保存历史
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": answer})


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="CryptoScholar — 密码学知识库智能体",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py query "RSA-2048 和 ECC-256 哪个更安全？"
  python main.py ingest
  python main.py stats
  python main.py chat
        """,
    )
    sub = parser.add_subparsers(dest="command", help="子命令")

    # query
    q = sub.add_parser("query", help="单次查询")
    q.add_argument("question", type=str, help="密码学问题")
    q.add_argument("--mode", type=str, default="mix",
                   choices=["naive", "local", "global", "hybrid", "mix"],
                   help="检索模式（默认 mix）")

    # ingest
    sub.add_parser("ingest", help="批量导入语料")

    # stats
    sub.add_parser("stats", help="查看知识库统计")

    # chat
    sub.add_parser("chat", help="交互式对话")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    agent = CryptoAgent()
    await agent.initialize()

    try:
        if args.command == "query":
            await cmd_query(agent, args.question, args.mode)
        elif args.command == "ingest":
            await cmd_ingest(agent)
        elif args.command == "stats":
            await cmd_stats(agent)
        elif args.command == "chat":
            await cmd_chat(agent)
    finally:
        await agent.finalize()


if __name__ == "__main__":
    asyncio.run(main())
