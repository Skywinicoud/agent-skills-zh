#!/usr/bin/env python3
"""按「段落索引 -> 新文本」批量替换 docx 段落文字，保留原有格式。

用法:
    python apply_rewrite.py 目标.docx rewrites.json
    python apply_rewrite.py 目标.docx rewrites.json --dry-run

rewrites.json 格式:
    {"4": "新的摘要正文……", "10": "新的段落……"}

说明:
    只替换文字，不重建段落、不改样式。新文本写入该段第一个 run，
    其余 run 置空，因此字体、字号、缩进、行距全部保留。
    索引以 read_aigc_report.py 输出的目标文档索引为准；
    报告与目标文档索引通常不一致，需按文本匹配后自行换算。

依赖: python-docx
"""
import argparse
import json
import sys


def set_paragraph_text(para, text):
    runs = para.runs
    if not runs:
        para.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("rewrites")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    try:
        from docx import Document
    except ImportError:
        sys.exit("缺少 python-docx，请换用装有该库的解释器")

    with open(args.rewrites, encoding="utf-8") as f:
        mapping = json.load(f)

    doc = Document(args.docx)
    paras = doc.paragraphs

    applied, missing = [], []
    for key, text in mapping.items():
        idx = int(key)
        if idx >= len(paras):
            missing.append(idx)
            continue
        old = paras[idx].text
        print(f"[{idx}] {len(old)} -> {len(text)} 字 | 原: {old[:24]}...")
        if not args.dry_run:
            set_paragraph_text(paras[idx], text)
        applied.append(idx)

    if missing:
        print(f"索引越界（段落总数 {len(paras)}）：{missing}")
    if args.dry_run:
        print(f"\n[dry-run] 将替换 {len(applied)} 段，未写盘")
        return

    doc.save(args.docx)
    print(f"\n已保存，替换 {len(applied)} 段：{args.docx}")


if __name__ == "__main__":
    main()
