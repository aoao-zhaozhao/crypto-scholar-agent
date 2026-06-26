"""语料采集脚本 —— 批量下载密码学标准文档与经典论文。

数据源:
- IETF RFC (rfc-editor.org)
- NIST FIPS 197/202, SP 800 系列 (csrc.nist.gov)
- 中国 GM/T 国密标准 (gmbz.org.cn, 通过 gmbz_docs 仓库链接)
- 密码学经典论文 (pFarb/awesome-crypto-papers)

用法:
  python scripts/download_corpus.py            # 只打印清单（dry run）
  python scripts/download_corpus.py --download  # 实际下载
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import httpx

from src.config import RFC_DIR, NIST_DIR, GMT_DIR, PAPERS_DIR, CORPUS_DIR


# ═══════════════════════════════════════════════════════════════
# RFC 列表 —— 密码学核心 RFC
# ═══════════════════════════════════════════════════════════════

CRYPTO_RFCS = [
    # --- TLS / SSL ---
    ("8446", "TLS 1.3 Protocol"),
    ("5246", "TLS 1.2 Protocol"),
    ("4346", "TLS 1.1 Protocol"),
    ("2246", "TLS 1.0 Protocol"),
    ("8998", "TLS 1.3 with GM Ciphersuites (国密兼容)"),

    # --- 密钥交换 ---
    ("2631", "Diffie-Hellman Key Agreement"),
    ("3526", "MODP Diffie-Hellman Groups"),
    ("5054", "SRP for TLS Authentication"),
    ("5869", "HMAC-based Extract-and-Expand KDF (HKDF)"),
    ("7748", "Elliptic Curves for Security (X25519/X448)"),
    ("8032", "Edwards-Curve DSA (Ed25519)"),
    ("6090", "Fundamental ECDSA"),

    # --- 对称密码 ---
    ("3602", "AES-CBC Cipher Algorithm in TLS"),
    ("5288", "AES-GCM Cipher Suites for TLS"),
    ("8439", "ChaCha20 & Poly1305 for IETF Protocols"),

    # --- 哈希 & MAC ---
    ("6234", "US Secure Hash Algorithms (SHA)"),
    ("2104", "HMAC Keyed-Hashing"),
    ("8018", "PKCS #5 v2.1: PBKDF2"),

    # --- PKI & 证书 ---
    ("5280", "X.509 PKI Certificate and CRL Profile"),
    ("6960", "OCSP"),
    ("8555", "ACME (Let's Encrypt)"),

    # --- 后量子密码 ---
    ("8391", "XMSS: eXtended Merkle Signature Scheme"),
    ("8554", "LMS Hash-Based Signatures"),

    # --- 密码学基础 ---
    ("3447", "PKCS #1 v2.2: RSA Cryptography Specifications"),
    ("8017", "PKCS #1 v2.2 (obsoletes 3447)"),
    ("5246", "TLS 1.2"),
]

# ═══════════════════════════════════════════════════════════════
# NIST 标准列表
# ═══════════════════════════════════════════════════════════════

NIST_DOCS = [
    # FIPS
    ("FIPS 197", "AES", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.197.pdf"),
    ("FIPS 180-4", "Secure Hash Standard (SHS)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf"),
    ("FIPS 186-5", "Digital Signature Standard (DSS)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.186-5.pdf"),
    ("FIPS 198-1", "Keyed-Hash Message Authentication Code (HMAC)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.198-1.pdf"),
    ("FIPS 202", "SHA-3", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.202.pdf"),
    ("FIPS 203", "ML-KEM (Kyber)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf"),
    ("FIPS 204", "ML-DSA (Dilithium)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf"),
    ("FIPS 205", "SLH-DSA (SPHINCS+)", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf"),

    # SP 800 系列
    ("SP 800-38A", "Block Cipher Modes of Operation", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-38A.pdf"),
    ("SP 800-38D", "GCM Mode", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-38D.pdf"),
    ("SP 800-56A", "Pair-Wise Key-Establishment (Discrete Logarithm)", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-56Ar3.pdf"),
    ("SP 800-56B", "RSA-Based Key Transport", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-56Br2.pdf"),
    ("SP 800-57", "Key Management Recommendations", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57pt1r5.pdf"),
    ("SP 800-67", "Triple DES", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-67r2.pdf"),
    ("SP 800-131A", "Transitioning of Cryptographic Algorithms", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-131Ar2.pdf"),
    ("SP 800-175B", "Guideline for Using Crypto Standards", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-175Br1.pdf"),
    ("SP 800-186", "Elliptic Curve Cryptography", "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-186.pdf"),
]

# ═══════════════════════════════════════════════════════════════
# 国密标准列表（GM/T 核心标准）
# ═══════════════════════════════════════════════════════════════

GMT_DOCS = [
    # 通过 gmbz.org.cn 或 GitHub mirror
    # 以下为标准编号与名称（PDF 需要从 gmbz.org.cn 手动获取或使用 GmSSL 文档）
    ("GM/T 0002", "SM4 分组密码算法"),
    ("GM/T 0003", "SM2 椭圆曲线公钥密码算法"),
    ("GM/T 0004", "SM3 密码杂凑算法"),
    ("GM/T 0005", "随机性检测规范"),
    ("GM/T 0006", "密码应用标识规范"),
    ("GM/T 0009", "SM9 标识密码算法"),
    ("GM/T 0010", "SM2 密码算法使用规范"),
    ("GM/T 0015", "数字证书格式"),
    ("GM/T 0016", "智能密码钥匙密码应用接口"),
    ("GM/T 0018", "密码设备管理接口"),
    ("GM/T 0022", "IPSec VPN 技术规范"),
    ("GM/T 0024", "SSL VPN 技术规范"),
    ("GM/T 0028", "密码模块安全技术要求"),
    ("GM/T 0031", "安全电子签章密码技术规范"),
    ("GM/T 0034", "身份鉴别协议"),
    ("GM/T 0036", "非对称密码算法使用规范"),
    ("GM/T 0044", "SM9 标识密码算法 第5部分：参数定义"),
    ("GM/T 0050", "密码设备管理 设备管理技术规范"),
    ("GM/T 0054", "信息系统密码应用基本要求"),
    ("GB/T 32918", "SM2 椭圆曲线公钥密码算法（国标系列）"),
    ("GB/T 32905", "SM3 密码杂凑算法（国标）"),
    ("GB/T 32907", "SM4 分组密码算法（国标）"),
]

# ═══════════════════════════════════════════════════════════════
# 经典论文列表（基于 pFarb/awesome-crypto-papers）
# ═══════════════════════════════════════════════════════════════

CLASSIC_PAPERS = [
    # --- 基础 ---
    ("Diffie-Hellman 1976", "New Directions in Cryptography",
     "https://ee.stanford.edu/~hellman/publications/24.pdf"),
    ("Rivest-Shamir-Adleman 1978", "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems",
     "https://people.csail.mit.edu/rivest/Rsapaper.pdf"),

    # --- AES ---
    ("Daemen-Rijmen 2002", "The Design of Rijndael: AES",
     "https://csrc.nist.gov/csrc/media/projects/cryptographic-standards-and-guidelines/documents/aes-development/rijndael-ammended.pdf"),

    # --- SHA-3 ---
    ("Bertoni et al. 2011", "The Keccak SHA-3 submission (v3.2)",
     "https://keccak.team/files/Keccak-submission-3.pdf"),

    # --- ECC ---
    ("Bernstein 2006", "Curve25519: new Diffie-Hellman speed records",
     "https://cr.yp.to/ecdh/curve25519-20060209.pdf"),
    ("Miller 1985", "Uses of elliptic curves in cryptography (CRYPTO'85)",
     "https://link.springer.com/chapter/10.1007/3-540-39799-X_31"),

    # --- 零知识 ---
    ("Goldwasser-Micali-Rackoff 1985", "The Knowledge Complexity of Interactive Proof-Systems",
     "https://people.csail.mit.edu/silvio/Selected%20Scientific%20Papers/Proof%20Systems/The_Knowledge_Complexity_Of_Interactive_Proof_Systems.pdf"),

    # --- 后量子 ---
    ("Shor 1994", "Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms",
     "https://arxiv.org/abs/quant-ph/9508027"),
    ("Bos et al. 2018", "CRYSTALS-Kyber: a CCA-secure module-lattice-based KEM",
     "https://eprint.iacr.org/2017/634.pdf"),
    ("Ducas et al. 2018", "CRYSTALS-Dilithium: A Lattice-Based Digital Signature Scheme",
     "https://eprint.iacr.org/2017/633.pdf"),

    # --- 侧信道 ---
    ("Kocher 1996", "Timing Attacks on Implementations of DH, RSA, DSS, and Other Systems",
     "https://paulkocher.com/doc/TimingAttacks.pdf"),
    ("Kocher-Jaffe-Jun 1999", "Differential Power Analysis",
     "https://paulkocher.com/doc/DifferentialPowerAnalysis.pdf"),

    # --- TLS ---
    ("Rescorla 2018", "The Transport Layer Security (TLS) Protocol Version 1.3 (RFC 8446)",
     "https://www.rfc-editor.org/rfc/rfc8446.txt"),
]

# ═══════════════════════════════════════════════════════════════
# 下载逻辑
# ═══════════════════════════════════════════════════════════════

RFC_BASE = "https://www.rfc-editor.org/rfc/rfc{}.txt"


def download_rfcs(download: bool = False) -> dict[str, str]:
    """下载密码学 RFC。"""
    results = {}
    RFC_DIR.mkdir(parents=True, exist_ok=True)

    for rfc_id, title in CRYPTO_RFCS:
        url = RFC_BASE.format(rfc_id)
        filename = f"rfc{rfc_id}.txt"
        filepath = RFC_DIR / filename
        results[rfc_id] = url

        if download:
            print(f"   📥 RFC {rfc_id}: {title}")
            _download(url, filepath, delay=0.3)  # 礼貌限速

    return results


def download_nist(download: bool = False) -> dict[str, str]:
    """下载 NIST 标准 PDF。"""
    results = {}
    NIST_DIR.mkdir(parents=True, exist_ok=True)

    for doc_id, title, url in NIST_DOCS:
        safe_name = doc_id.replace(" ", "_").replace(".", "-") + ".pdf"
        filepath = NIST_DIR / safe_name
        results[doc_id] = url

        if download:
            print(f"   📥 {doc_id}: {title}")
            _download(url, filepath, delay=0.5)

    return results


def download_papers(download: bool = False) -> dict[str, str]:
    """下载经典论文。"""
    results = {}
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)

    for label, title, url in CLASSIC_PAPERS:
        # 文件名用标签
        ext = ".txt" if url.endswith(".txt") else ".pdf"
        safe_name = label.replace(" ", "_").replace("/", "-") + ext
        filepath = PAPERS_DIR / safe_name
        results[label] = url

        if download:
            print(f"   📥 {label}: {title}")
            _download(url, filepath, delay=0.5)

    return results


def print_gmt_guide() -> None:
    """打印国密标准获取指南（gmbz.org.cn 需要交互式下载）。"""
    print("\n" + "=" * 60)
    print("   🇨🇳 国密标准 (GM/T) 获取指南")
    print("=" * 60)
    print("""
  国密标准 PDF 需从以下渠道获取：

  1. gmbz.org.cn (国家密码管理局标准信息网站)
     直接搜索标准编号即可下载 PDF

  2. GitHub 辅助工具: starnightcyber/gmbz_docs
     https://github.com/starnightcyber/gmbz_docs
     仓库内 scripts/download.py 可批量下载（需修复链接）

  3. GmSSL 项目文档（包含算法详细说明）:
     https://github.com/guanzhi/GmSSL
     https://gmssl.cn/docs/

  4. 腾讯 Kona SM Suite 文档:
     https://github.com/Tencent/TencentKonaSMSuite

  手工下载后，将 PDF 放入: {gmt_dir}
""".format(gmt_dir=GMT_DIR))


def _download(url: str, filepath: Path, delay: float = 0.5) -> bool:
    """下载单个文件，带重试与延迟。"""
    if filepath.exists():
        print(f"      ⏭ 跳过（已存在）")
        return True

    for attempt in range(3):
        try:
            with httpx.Client(timeout=60, follow_redirects=True) as client:
                resp = client.get(url)
                resp.raise_for_status()
                filepath.write_bytes(resp.content)
                return True
        except Exception as exc:
            print(f"      ⚠️ 第{attempt+1}次失败: {exc}")
            time.sleep(2 ** attempt)
    return False


# ═══════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    parser = argparse.ArgumentParser(description="密码学语料批量下载")
    parser.add_argument("--download", action="store_true", help="实际下载（否则仅打印清单）")
    parser.add_argument("--rfcs-only", action="store_true", help="只下载 RFC")
    parser.add_argument("--nist-only", action="store_true", help="只下载 NIST")
    parser.add_argument("--papers-only", action="store_true", help="只下载论文")
    args = parser.parse_args()

    do_all = not (args.rfcs_only or args.nist_only or args.papers_only)

    print("=" * 60)
    print("   🔐 密码学语料采集")
    print("=" * 60)

    if do_all or args.rfcs_only:
        print(f"\n📡 RFC 标准 ({len(CRYPTO_RFCS)} 篇)")
        print("-" * 40)
        urls = download_rfcs(download=args.download)
        for rid, url in urls.items():
            print(f"   RFC {rid}: {url}")

    if do_all or args.nist_only:
        print(f"\n🏛️  NIST 标准 ({len(NIST_DOCS)} 篇)")
        print("-" * 40)
        urls = download_nist(download=args.download)
        for did, url in urls.items():
            print(f"   {did}: {url}")

    if do_all or args.papers_only:
        print(f"\n📄 经典论文 ({len(CLASSIC_PAPERS)} 篇)")
        print("-" * 40)
        urls = download_papers(download=args.download)
        for label, url in urls.items():
            print(f"   {label}: {url}")

    print_gmt_guide()

    if not args.download:
        print("\n💡 使用 --download 参数执行实际下载")
        print(f"   下载后存放位置: {CORPUS_DIR}")
    else:
        print("\n✅ 下载完成！")


if __name__ == "__main__":
    main()
