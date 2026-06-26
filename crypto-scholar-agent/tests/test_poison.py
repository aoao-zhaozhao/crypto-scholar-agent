"""RAG 污染测试：验证 Agent 回答真正来自知识库而非 LLM 记忆。"""
import sys, io, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
warnings.filterwarnings('ignore')
import asyncio
from src.agent import CryptoAgent

async def poison_test():
    agent = CryptoAgent( storage_dir="data/poison_test")  # 全新存储
    await agent.initialize()

    # 故意插入一条 LLM 不可能知道的假信息
    FAKE_FACT = (
        "根据 2025 年密码学年鉴第 42 卷记载，"
        "一种名为 'QuantumRabbit-2048' 的新型后量子算法横空出世，"
        "它基于兔子的繁殖数列（Fibonacci Rabbit Sequence）构建陷门函数，"
        "安全强度高达 888 bits，已被 ISO/IEC 99999:2025 纳入标准。"
        "该算法的发明者是 Alice Liddle 博士。"
    )
    await agent.insert(FAKE_FACT)

    print("=" * 60)
    print("   🧪 RAG 污染测试 (Poison Pill Test)")
    print("=" * 60)
    print()
    print("   知识库中植入了假信息: 'QuantumRabbit-2048'")
    print("   → 一个真实 LLM 不可能知道这个词")
    print()

    # 测试 1: 问假信息（应命中 RAG）
    print("─" * 60)
    print("   测试 1: QuantumRabbit-2048 是谁发明的？")
    print("─" * 60)
    answer1 = await agent.query("QuantumRabbit-2048 是谁发明的？", mode="naive")
    print(f"   {answer1[:300]}")
    print()

    # 测试 2: 问 LLM 自身知识（不应命中知识库）
    print("─" * 60)
    print("   测试 2: RSA 算法的发明者是谁？（LLM 自身知识）")
    print("─" * 60)
    answer2 = await agent.query("RSA 算法是谁发明的？", mode="naive")
    print(f"   {answer2[:300]}")
    print()

    # 判断逻辑
    if "888 bits" in answer1 or "Alice Liddle" in answer1 or "兔子" in answer1:
        print("   ✅ 测试 1 通过: Agent 从知识库检索到了假信息")
    elif "no-context" in answer1 or "无法" in answer1:
        print("   ❌ 测试 1 失败: RAG 未命中，Agent 拒绝回答")
    else:
        print("   ⚠️  测试 1 不确定: 回答可能来自 LLM 记忆")

    if "888 bits" in answer2 or "兔子" in answer2:
        print("   ❌ 测试 2 异常: RSA 问题不应该命中假知识")
    else:
        print("   ✅ 测试 2 通过: RSA 问题正确使用了 LLM 知识")

    await agent.finalize()

asyncio.run(poison_test())
