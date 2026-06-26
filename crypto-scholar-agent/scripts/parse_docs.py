"""文档解析 & 分块 —— PDF → Markdown → 密码学标准结构分块。

支持:
- RFC 纯文本：按 section 分块
- NIST PDF：提取文本后按标准章节分块
- 论文 PDF：按章节/段落智能分块

输出统一为 Markdown，存放在 corpus/processed/ 下。

用法:
  python scripts/parse_docs.py              # 解析全部语料
  python scripts/parse_docs.py --rfcs-only  # 只解析 RFC
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pypdf import PdfReader

from src.config import RFC_DIR, NIST_DIR, GMT_DIR, PAPERS_DIR, CORPUS_DIR, PROCESSED_DIR


# ═══════════════════════════════════════════════════════════════
# RFC 解析 —— 按 Section 分块
# ═══════════════════════════════════════════════════════════════

def parse_rfc(filepath: Path) -> list[dict]:
    """解析 RFC 纯文本，按 section 分块。

    返回: [{"title": "1. Introduction", "content": "...", "rfc_id": "8446"}, ...]
    """
    text = filepath.read_text(encoding="utf-8", errors="replace")
    rfc_id = filepath.stem.replace("rfc", "")

    # 匹配 Section 标题: "1.  Introduction\n" 或 "1.1.  Subsection\n"
    section_pattern = re.compile(
        r"^(\d+(?:\.\d+)*)\.?\s{1,3}(.+)$", re.MULTILINE
    )

    # 找到所有 section 边界
    sections = []
    for m in section_pattern.finditer(text):
        sections.append({
            "start": m.start(),
            "end": None,
            "number": m.group(1),
            "title": m.group(2).strip(),
        })

    if not sections:
        # 无标准 section，整篇作为一个块
        return [{
            "title": f"RFC {rfc_id}",
            "content": text,
            "rfc_id": rfc_id,
            "section": "",
        }]

    # 设置每节的结束位置
    for i in range(len(sections) - 1):
        sections[i]["end"] = sections[i + 1]["start"]
    sections[-1]["end"] = len(text)

    # 提取内容
    chunks = []
    for sec in sections:
        content = text[sec["start"]:sec["end"]].strip()
        if len(content) < 100:     # 跳过过短的节（如纯标题）
            continue

        chunks.append({
            "title": f"RFC {rfc_id} §{sec['number']} {sec['title']}",
            "content": content,
            "rfc_id": rfc_id,
            "section": sec["number"],
        })

    return chunks


def save_rfc_chunks(filepath: Path, output_dir: Path) -> int:
    """解析单个 RFC 并保存为分块 Markdown。返回分块数。"""
    chunks = parse_rfc(filepath)
    rfc_id = filepath.stem.replace("rfc", "")
    out_dir = output_dir / "rfcs"
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, chunk in enumerate(chunks):
        sec = chunk["section"].replace(".", "_") or f"chunk_{i}"
        out_path = out_dir / f"rfc{rfc_id}_{sec}.md"
        content = f"# {chunk['title']}\n\n{chunk['content']}"
        out_path.write_text(content, encoding="utf-8")

    return len(chunks)


# ═══════════════════════════════════════════════════════════════
# NIST PDF 解析
# ═══════════════════════════════════════════════════════════════

def parse_nist_pdf(filepath: Path, output_dir: Path) -> int:
    """解析 NIST PDF 文档，按章节分块。返回分块数。"""
    try:
        reader = PdfReader(str(filepath))
    except Exception as exc:
        print(f"   ⚠️ 无法读取 PDF: {filepath.name} ({exc})")
        return 0

    # 提取所有页文本
    full_text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            full_text += page_text + "\n"

    if not full_text.strip():
        print(f"   ⚠️ 无可提取文本: {filepath.name}")
        return 0

    # 按章节标题分块（NIST 文档通常用 "1. Introduction" 等格式）
    section_pattern = re.compile(
        r"^(\d+(?:\.\d+)*)\s{1,5}([A-Z][^\n]{2,80})$", re.MULTILINE
    )
    chunks = _split_by_sections(full_text, section_pattern)

    doc_id = filepath.stem
    out_dir = output_dir / "standards"
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, chunk in enumerate(chunks):
        out_path = out_dir / f"nist_{doc_id}_{i:02d}.md"
        out_path.write_text(chunk["content"], encoding="utf-8")

    return len(chunks)


# ═══════════════════════════════════════════════════════════════
# 论文 PDF 解析
# ═══════════════════════════════════════════════════════════════

def parse_paper_pdf(filepath: Path, output_dir: Path) -> int:
    """解析密码学论文 PDF。返回分块数。"""
    try:
        reader = PdfReader(str(filepath))
    except Exception as exc:
        print(f"   ⚠️ 无法读取 PDF: {filepath.name} ({exc})")
        return 0

    full_text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            full_text += page_text + "\n"

    if not full_text.strip():
        print(f"   ⚠️ 无可提取文本: {filepath.name}")
        return 0

    # 按段落分块（论文格式多样，使用宽松策略）
    chunks = _split_by_paragraphs(full_text, max_chunk_len=6000)

    doc_id = filepath.stem
    out_dir = output_dir / "papers"
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, chunk in enumerate(chunks):
        out_path = out_dir / f"paper_{doc_id}_{i:02d}.md"
        out_path.write_text(chunk["content"], encoding="utf-8")

    return len(chunks)


# ═══════════════════════════════════════════════════════════════
# 通用工具
# ═══════════════════════════════════════════════════════════════

def _split_by_sections(text: str, pattern: re.Pattern) -> list[dict]:
    """按正则匹配的标题分块。"""
    matches = list(pattern.finditer(text))
    if not matches:
        return [{"title": "全文", "content": f"# 全文\n\n{text}"}]

    chunks = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        if len(content) > 100:
            chunks.append({
                "title": f"{m.group(1)} {m.group(2)}",
                "content": f"# {m.group(1)} {m.group(2)}\n\n{content}",
            })
    return chunks


def _split_by_paragraphs(text: str, max_chunk_len: int = 6000) -> list[dict]:
    """按段落分块，控制每个块的长度。"""
    paragraphs = text.split("\n\n")
    chunks = []
    current = ""
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(current) + len(p) > max_chunk_len and current:
            chunks.append({"title": "段落", "content": current})
            current = p
        else:
            current = (current + "\n\n" + p).strip()
    if current:
        chunks.append({"title": "段落", "content": current})
    return chunks


# ═══════════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    parser = argparse.ArgumentParser(description="密码学语料解析 & 分块")
    parser.add_argument("--rfcs-only", action="store_true")
    parser.add_argument("--nist-only", action="store_true")
    parser.add_argument("--papers-only", action="store_true")
    args = parser.parse_args()

    do_all = not (args.rfcs_only or args.nist_only or args.papers_only)
    total = 0
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # ── RFC ──
    if do_all or args.rfcs_only:
        print(f"\n📡 解析 RFC ...")
        rfc_files = sorted(RFC_DIR.glob("*.txt")) if RFC_DIR.exists() else []
        if not rfc_files:
            print("   (无 RFC 文件，请先运行 download_corpus.py --download)")
        for fp in rfc_files:
            n = save_rfc_chunks(fp, PROCESSED_DIR)
            total += n
            print(f"   ✅ {fp.name} → {n} chunks")

    # ── NIST ──
    if do_all or args.nist_only:
        print(f"\n🏛️  解析 NIST 标准 ...")
        nist_files = sorted(NIST_DIR.glob("*.pdf")) if NIST_DIR.exists() else []
        if not nist_files:
            print("   (无 NIST 文件，请先运行 download_corpus.py --download)")
        for fp in nist_files:
            n = parse_nist_pdf(fp, PROCESSED_DIR)
            total += n
            print(f"   ✅ {fp.name} → {n} chunks")

    # ── 论文 ──
    if do_all or args.papers_only:
        print(f"\n📄 解析论文 ...")
        paper_files = sorted(PAPERS_DIR.glob("*.pdf")) if PAPERS_DIR.exists() else []
        # 也处理 txt 格式论文
        paper_files += sorted(PAPERS_DIR.glob("*.txt")) if PAPERS_DIR.exists() else []
        if not paper_files:
            print("   (无论文文件，请先运行 download_corpus.py --download)")
        for fp in paper_files:
            if fp.suffix == ".pdf":
                n = parse_paper_pdf(fp, PROCESSED_DIR)
            else:
                # txt 直接复制为 md
                content = fp.read_text(encoding="utf-8", errors="replace")
                out_dir = PROCESSED_DIR / "papers"
                out_dir.mkdir(parents=True, exist_ok=True)
                out_path = out_dir / f"{fp.stem}.md"
                out_path.write_text(content, encoding="utf-8")
                n = 1
            total += n
            print(f"   ✅ {fp.name} → {n} chunks")

    print(f"\n✅ 解析完成，总计 {total} 个分块，输出目录: {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
