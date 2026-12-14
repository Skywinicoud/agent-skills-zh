#!/usr/bin/env python3
"""解析 AIGC 检测报告（Word 标红版），按字体颜色分级输出段落。

用法:
    python read_aigc_report.py 报告.docx
    python read_aigc_report.py 报告.docx --json flagged.json
    python read_aigc_report.py 报告.docx --only flagged

依赖: python-docx
"""
import argparse
import json
import sys
from collections import Counter

LEVELS = {
    "F12828": "RED",     # 高风险
    "F39800": "ORANGE",  # 中风险
    "9D91E9": "PURPLE",  # 低风险
}
ORDER = {"RED": 0, "ORANGE": 1, "PURPLE": 2, "MULTI": 3, "CLEAN": 4}


def run_color(run):
    try:
        rgb = run.font.color.rgb
    except Exception:
        return None
    return str(rgb).upper() if rgb else None


def classify(para):
    colors = {run_color(r) for r in para.runs if r.text.strip()}
    if not colors:
        return "CLEAN"
    hits = {LEVELS[c] for c in colors if c in LEVELS}
    if len(hits) == 1:
        return hits.pop()
    if len(hits) > 1:
        return "RED" if "RED" in hits else sorted(hits)[0]
    if len(colors) > 1:
        return "MULTI"
    return "CLEAN"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--json", help="导出命中段落为 JSON（索引 -> 文本）")
    ap.add_argument("--only", choices=["flagged", "all"], default="flagged")
    args = ap.parse_args()

    try:
        from docx import Document
    except ImportError:
        sys.exit("缺少 python-docx，请换用装有该库的解释器")

    doc = Document(args.report)
    rows = []
    for i, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        if not text:
            continue
        rows.append({"index": i, "level": classify(p), "text": text})

    counter = Counter(r["level"] for r in rows)
    total_chars = sum(len(r["text"]) for r in rows)
    flagged = [r for r in rows if r["level"] in ("RED", "ORANGE", "PURPLE", "MULTI")]
    flagged_chars = sum(len(r["text"]) for r in flagged)

    print("段落统计：", dict(counter))
    print(f"命中 {len(flagged)} 段 / 共 {len(rows)} 段")
    if total_chars:
        print(f"命中字数占比：{flagged_chars / total_chars:.1%}（{flagged_chars}/{total_chars}）")
    print("-" * 60)

    show = sorted(rows, key=lambda r: (ORDER[r["level"]], r["index"]))
    if args.only == "flagged":
        show = [r for r in show if r["level"] != "CLEAN"]

    for r in show:
        print(f"[{r['level']}] {r['index']} | {r['text']}")

    if args.json:
        payload = {str(r["index"]): r["text"] for r in flagged}
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"\n已导出 {len(payload)} 段到 {args.json}")


if __name__ == "__main__":
    main()
