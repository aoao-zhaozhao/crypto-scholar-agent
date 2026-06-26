"""端到端测试 —— 50 道密码学测试题 + 评估。

用法:
  python tests/test_agent.py                  # 运行全部 50 题
  python tests/test_agent.py --count 10       # 抽样 10 题
  python tests/test_agent.py --category 国密   # 按分类测试
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

# 添加项目根目录到 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agent import CryptoAgent


# ═══════════════════════════════════════════════════════════════
# 50 道密码学测试题
# ═══════════════════════════════════════════════════════════════

TEST_QUESTIONS = [
    # ── 对称密码 (10 题) ─────────────────────────────────
    {"id": "SYM-01", "category": "对称密码", "question": "AES-128、AES-192、AES-256 在安全强度和轮数上有什么区别？"},
    {"id": "SYM-02", "category": "对称密码", "question": "GCM 模式和 CBC 模式的区别是什么？什么场景用哪个？"},
    {"id": "SYM-03", "category": "对称密码", "question": "SM4 算法的分组长度、密钥长度各是多少？与 AES 相比有何异同？"},
    {"id": "SYM-04", "category": "对称密码", "question": "ChaCha20-Poly1305 相比 AES-GCM 有什么优势？适合哪些场景？"},
    {"id": "SYM-05", "category": "对称密码", "question": "DES 为什么不再安全？3DES 的安全强度是多少？"},
    {"id": "SYM-06", "category": "对称密码", "question": "什么是分组密码的工作模式？ECB 模式为什么危险？"},
    {"id": "SYM-07", "category": "对称密码", "question": "AES 的 S-Box 是如何构造的？基于什么数学结构？"},
    {"id": "SYM-08", "category": "对称密码", "question": "侧信道攻击中的差分能量分析 (DPA) 如何攻击 AES 实现？"},
    {"id": "SYM-09", "category": "对称密码", "question": "AES-NI 指令集加速的原理是什么？性能提升多少？"},
    {"id": "SYM-10", "category": "对称密码", "question": "Padding Oracle Attack 是什么？如何防范？"},

    # ── 公钥密码 (10 题) ─────────────────────────────────
    {"id": "PKC-01", "category": "公钥密码", "question": "RSA-2048 的安全强度相当于对称密码多少 bits？为什么？"},
    {"id": "PKC-02", "category": "公钥密码", "question": "ECC 相比 RSA 有什么优势？256-bit ECC 等价于多少 bit RSA？"},
    {"id": "PKC-03", "category": "公钥密码", "question": "SM2 和 NIST P-256 基于的椭圆曲线参数有什么不同？"},
    {"id": "PKC-04", "category": "公钥密码", "question": "什么是离散对数问题 (DLP)？哪些密码算法的安全性基于 DLP？"},
    {"id": "PKC-05", "category": "公钥密码", "question": "Shor 算法对 RSA 和 ECC 分别有什么威胁？需要多少量子比特？"},
    {"id": "PKC-06", "category": "公钥密码", "question": "ML-KEM (CRYSTALS-Kyber) 基于什么数学难题？密钥大小是多少？"},
    {"id": "PKC-07", "category": "公钥密码", "question": "ML-DSA (CRYSTALS-Dilithium) 和 SLH-DSA (SPHINCS+) 在签名大小和速度上有何区别？"},
    {"id": "PKC-08", "category": "公钥密码", "question": "什么是混合加密 (Hybrid Encryption)？为什么 TLS 同时使用 RSA 和 AES？"},
    {"id": "PKC-09", "category": "公钥密码", "question": "ElGamal 加密的 IND-CPA 安全性基于什么假设？"},
    {"id": "PKC-10", "category": "公钥密码", "question": "SM9 标识密码算法 (IBE) 的核心思想是什么？适用于什么场景？"},

    # ── 哈希函数 (7 题) ──────────────────────────────────
    {"id": "HSH-01", "category": "哈希函数", "question": "SHA-256 和 SHA-3 在构造方式上有什么根本不同（Merkle-Damgård vs Sponge）？"},
    {"id": "HSH-02", "category": "哈希函数", "question": "SM3 密码杂凑算法的输出长度是多少？与 SHA-256 相比有何安全性差异？"},
    {"id": "HSH-03", "category": "哈希函数", "question": "什么是长度扩展攻击 (Length Extension Attack)？SHA-3 为什么免疫此攻击？"},
    {"id": "HSH-04", "category": "哈希函数", "question": "HMAC 与普通 Hash(key||message) 有什么区别？为什么 HMAC 更安全？"},
    {"id": "HSH-05", "category": "哈希函数", "question": "生日攻击的原理是什么？对 SHA-256 需要多少次操作？"},
    {"id": "HSH-06", "category": "哈希函数", "question": "BLAKE3 相比 SHA-3 有什么性能优势？"},
    {"id": "HSH-07", "category": "哈希函数", "question": "什么是 Merkle 树？在密码学中有哪些应用场景？"},

    # ── 密码协议 (8 题) ──────────────────────────────────
    {"id": "PRO-01", "category": "密码协议", "question": "TLS 1.3 相比 TLS 1.2 在握手上做了哪些简化？带来什么安全提升？"},
    {"id": "PRO-02", "category": "密码协议", "question": "TLS 1.3 的 0-RTT 模式是什么？有什么安全隐患？"},
    {"id": "PRO-03", "category": "密码协议", "question": "什么是前向安全性 (Forward Secrecy)？哪些密钥交换算法提供 FS？"},
    {"id": "PRO-04", "category": "密码协议", "question": "国密 TLCP 与 TLS 1.3 的主要区别是什么？使用哪些国密算法？"},
    {"id": "PRO-05", "category": "密码协议", "question": "Signal Protocol 的双棘轮 (Double Ratchet) 机制是如何工作的？"},
    {"id": "PRO-06", "category": "密码协议", "question": "Diffie-Hellman 密钥交换如何防范中间人攻击？"},
    {"id": "PRO-07", "category": "密码协议", "question": "什么是 PAKE (Password-Authenticated Key Exchange)？OPAQUE 协议的原理？"},
    {"id": "PRO-08", "category": "密码协议", "question": "WireGuard 使用哪些密码算法？为什么不支持 PQC？"},

    # ── 数字签名 (5 题) ──────────────────────────────────
    {"id": "SIG-01", "category": "数字签名", "question": "Ed25519 相比 ECDSA 有什么优势？为什么现代协议倾向选择 EdDSA？"},
    {"id": "SIG-02", "category": "数字签名", "question": "Schnorr 签名与 ECDSA 的数学区别是什么？Schnorr 有什么独特优势？"},
    {"id": "SIG-03", "category": "数字签名", "question": "BLS 签名相比单个 ECDSA 签名有什么聚合优势？在区块链中如何应用？"},
    {"id": "SIG-04", "category": "数字签名", "question": "SM2 签名算法与 ECDSA 的签名/验签流程有何异同？"},
    {"id": "SIG-05", "category": "数字签名", "question": "环签名 (Ring Signature) 的匿名性是如何保证的？与群签名的区别？"},

    # ── 国密专题 (5 题) ──────────────────────────────────
    {"id": "GMT-01", "category": "国密", "question": "国密 SM 系列算法体系包含哪些算法？各用于什么场景？"},
    {"id": "GMT-02", "category": "国密", "question": "SM2 的参数 sm2p256v1 曲线与 NIST P-256 曲线在参数选择上有何不同？"},
    {"id": "GMT-03", "category": "国密", "question": "GM/T 0054《信息系统密码应用基本要求》对密码应用提出了哪些等级要求？"},
    {"id": "GMT-04", "category": "国密", "question": "ZUC 祖冲之算法的设计目标是什么？在 5G 中如何使用？"},
    {"id": "GMT-05", "category": "国密", "question": "如何在国际化应用中同时支持国密与国际标准密码算法？有哪些工程实践？"},

    # ── 零知识证明 & 前沿 (5 题) ────────────────────────
    {"id": "ZKP-01", "category": "零知识证明", "question": "zk-SNARK 和 zk-STARK 在信任设置、证明大小、验证速度上有什么区别？"},
    {"id": "ZKP-02", "category": "零知识证明", "question": "什么是同态加密？全同态加密 (FHE) 目前有哪些主流方案？"},
    {"id": "ZKP-03", "category": "零知识证明", "question": "NIST 后量子密码标准化目前进展到第几轮？选出了哪些算法？"},
    {"id": "ZKP-04", "category": "零知识证明", "question": "差分隐私 (Differential Privacy) 的 ε 参数代表什么？ε=1 与 ε=10 哪个更私密？"},
    {"id": "ZKP-05", "category": "零知识证明", "question": "多方安全计算 (MPC) 的主要技术路线有哪些（GC/SS/HE）？各有什么优缺点？"},
]


# ═══════════════════════════════════════════════════════════════
# 评估器
# ═══════════════════════════════════════════════════════════════

async def run_evaluation(
    agent: CryptoAgent,
    questions: list[dict],
    mode: str = "mix",
) -> dict:
    """运行评估，返回统计结果。"""
    results = []
    total_time = 0.0

    for i, q in enumerate(questions):
        print(f"\n{'='*60}")
        print(f"   [{q['id']}] {q['category']}")
        print(f"   Q: {q['question'][:80]}...")
        print(f"{'='*60}")

        start = time.time()
        try:
            answer = await agent.query(q["question"], mode=mode)
            elapsed = time.time() - start
            total_time += elapsed

            result = {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "answer": answer[:500],    # 截断存储
                "time_seconds": round(elapsed, 2),
                "answer_length": len(answer),
            }
            print(f"   ⏱ {elapsed:.1f}s | 回答长度: {len(answer)} 字符")
            print(f"   A: {answer[:200]}...")

        except Exception as exc:
            elapsed = time.time() - start
            result = {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "answer": f"ERROR: {exc}",
                "time_seconds": round(elapsed, 2),
                "answer_length": 0,
            }
            print(f"   ❌ 失败: {exc}")

        results.append(result)

    # 统计
    avg_time = total_time / len(questions) if questions else 0
    avg_len = sum(r["answer_length"] for r in results) / len(results) if results else 0
    errors = sum(1 for r in results if r["answer"].startswith("ERROR"))

    summary = {
        "total_questions": len(questions),
        "total_time": round(total_time, 1),
        "avg_time": round(avg_time, 2),
        "avg_answer_length": int(avg_len),
        "errors": errors,
        "mode": mode,
        "results": results,
    }

    return summary


def print_summary(summary: dict) -> None:
    """打印评估摘要。"""
    print("\n" + "=" * 60)
    print("   📊 评估报告")
    print("=" * 60)
    print(f"   总题数:     {summary['total_questions']}")
    print(f"   总耗时:     {summary['total_time']:.1f}s")
    print(f"   平均耗时:   {summary['avg_time']:.2f}s")
    print(f"   平均长度:   {summary['avg_answer_length']} 字符")
    print(f"   错误数:     {summary['errors']}")
    print(f"   检索模式:   {summary['mode']}")

    # 按分类统计
    print(f"\n   分类统计:")
    categories: dict[str, list] = {}
    for r in summary["results"]:
        cat = r["category"]
        categories.setdefault(cat, []).append(r)

    for cat, items in categories.items():
        avg_t = sum(i["time_seconds"] for i in items) / len(items)
        print(f"     {cat:<10} {len(items)} 题 | 平均 {avg_t:.1f}s")


# ═══════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════

async def main() -> None:
    parser = argparse.ArgumentParser(description="密码学 Agent 端到端测试")
    parser.add_argument("--count", type=int, default=0, help="测试题数量（0=全部）")
    parser.add_argument("--category", type=str, default="", help="按分类筛选（如 国密/对称密码）")
    parser.add_argument("--mode", type=str, default="mix",
                        choices=["naive", "local", "global", "hybrid", "mix"],
                        help="LightRAG 检索模式")
    parser.add_argument("--output", type=str, default="", help="结果输出 JSON 路径")
    args = parser.parse_args()

    # 筛选题目
    questions = TEST_QUESTIONS
    if args.category:
        questions = [q for q in questions if args.category in q["category"]]
    if args.count > 0:
        questions = questions[: args.count]

    print(f"🔐 CryptoAgent 端到端测试")
    print(f"   题目数: {len(questions)} | 模式: {args.mode}")

    # 初始化 Agent
    agent = CryptoAgent()
    await agent.initialize()

    # 打印知识库状态
    stats = await agent.stats()
    print(f"   知识库文档数: {stats.get('total_documents', 'N/A')}")

    try:
        summary = await run_evaluation(agent, questions, mode=args.mode)
        print_summary(summary)

        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps(summary, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"\n📝 详细结果已保存至: {out_path}")

    finally:
        await agent.finalize()


if __name__ == "__main__":
    asyncio.run(main())
