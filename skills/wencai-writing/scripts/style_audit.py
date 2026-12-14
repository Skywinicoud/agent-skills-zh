#!/usr/bin/env python3
"""Wencai style audit - quantitative check for generated Chinese prose.

Usage:
    python style_audit.py draft.txt
    python style_audit.py draft.txt --keywords 坚守,沉潜,时代 --level L2
    type draft.txt | python style_audit.py --json

Standard library only. Reports objective numbers; whether a number is acceptable
is decided by the writer against references/00-style-core.md section 2.
"""
import argparse
import json
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

CJK = r"\u4e00-\u9fff"
HAN = re.compile(f"[{CJK}]")
SENT_END = "。！？!?…"
CLAUSE_SEP = "，,、；;：:"
EXPLAIN_MARKERS = ["这说明", "也就是说", "正因为", "可见", "其意在", "换言之", "意在", "即是", "所谓", "诚哉", "斯言"]

BANNED = {
    "高级词汇（文言替代）": ["吾辈", "若否", "理固宜然", "揆诸", "尘寰", "落墨", "甚巨", "多矣", "史不绝书", "明乎此", "力行之", "臻之", "方明大道"],
    "表态式宏大套语": ["前所未有的伟大时代", "前无古人的伟大事业", "时代丹青", "闪耀寰宇", "照彻世界", "恢弘壮丽", "图南未可料", "变化有鲲鹏"],
    "口号祈使": ["行动吧", "何须再等", "让我们", "朋友们，学会"],
    "训诫句式": ["答案不言而喻", "岂是", "该有的", "何须再等"],
}

# "four" = share of clauses that are exactly 4 Han characters (directly measurable).
# Textbook measurement: 9%-12% per essay, 18% for a mixed sample (corpus/01 §3.6).
TARGETS = {
    "L3": {"sent": (30, 36), "clause": (9, 11), "four": (9, 18), "quote": 6, "bang": 2},
    "L2": {"sent": (25, 32), "clause": (8, 11), "four": (4, 12), "quote": 3, "bang": 2},
    "L1": {"sent": (20, 28), "clause": (7, 11), "four": (1, 6), "quote": 1, "bang": 1},
    "L0": {"sent": (0, 20), "clause": (0, 10), "four": (0, 2), "quote": 0, "bang": 0},
}

# The 48 four-character expressions catalogued in corpus/01-wencai-techniques.md §3.2.
IDIOMS = [
    "扎根沉潜", "素履以往", "且歌且行", "蝇营狗苟", "终南捷径", "遥遥无期",
    "疲惫不堪", "黯然欲灭", "勤勤恳恳", "享誉寰宇", "名动天下", "万卷诗书",
    "仰望星空", "随波逐流", "人云亦云", "脚踏实地", "群星璀璨", "笃行不怠",
    "日月荏苒", "居诸不息", "深空寰宇", "无边无际", "静水流深", "江流浩浩",
    "拨雪寻春", "烧灯续昼", "生生不息", "涓涓不断", "源源不断", "姹紫嫣红",
    "百花齐放", "自力更生", "埋头苦干", "上下求索", "生搬硬套", "照猫画虎",
    "邯郸学步", "下笔千言", "离题万里", "画龙点睛", "行云流水", "娓娓道来",
    "情理并茂", "回眸一笑", "文采斐然", "内容丰赡", "扶摇直上", "举重若轻",
]


def han_len(s):
    return len(HAN.findall(s))


def split_sentences(text):
    buf, out = "", []
    for ch in text:
        buf += ch
        if ch in SENT_END:
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return [s for s in out if han_len(s) > 0]


def split_clauses(sentences):
    out = []
    for s in sentences:
        for part in re.split(f"[{re.escape(CLAUSE_SEP + SENT_END)}]", s):
            part = part.strip()
            if han_len(part) > 0:
                out.append(part)
    return out


def quote_count(text):
    pairs = re.findall(r"「([^」]{1,120})」|“([^”]{1,120})”|\"([^\"]{1,120})\"|《([^》]{1,40})》", text)
    items = [next(g for g in p if g) for p in pairs]
    return items


def unannotated_quotes(text, quotes):
    """Quotes with no explanatory marker within the following 45 characters."""
    bad = []
    for q in quotes:
        if len(q) < 8:
            continue
        pos = text.find(q)
        if pos < 0:
            continue
        tail = text[pos + len(q): pos + len(q) + 45]
        if not any(m in tail for m in EXPLAIN_MARKERS):
            bad.append(q[:24])
    return bad


def same_head_runs(sentences):
    runs, cur, prev = [], 1, None
    for s in sentences:
        head = re.sub(rf"[^{CJK}]", "", s)[:2]
        if len(head) < 2:
            continue
        if head == prev:
            cur += 1
        else:
            if cur >= 3:
                runs.append((prev, cur))
            cur, prev = 1, head
    if cur >= 3:
        runs.append((prev, cur))
    return runs


def long_unpunctuated(text):
    parts = re.split(f"[{re.escape(CLAUSE_SEP + SENT_END)}]", text)
    return [p.strip()[:40] for p in parts if han_len(p) > 60]


def info_units(paragraphs):
    """Rough proxy: digits, book/person marks, quotes, causal markers."""
    empty = []
    for i, p in enumerate(paragraphs, 1):
        hit = bool(re.search(r"[0-9０-９]|《[^》]+》|「[^」]+」|“[^”]+”", p)) or any(
            m in p for m in ["因为", "所以", "因此", "可见", "由于", "导致", "意味着", "即", "在于", "使得"]
        )
        if not hit:
            empty.append(i)
    return empty


def audit(text, keywords, level):
    text = text.replace("\r", "")
    # Windows OCR inserts spaces between Chinese glyphs; normalise for measurement only.
    text = re.sub(rf"(?<=[{CJK}])[ \t]+(?=[{CJK}\u3000-\u303f\uff00-\uffef])", "", text)
    text = re.sub(rf"(?<=[\u3000-\u303f\uff00-\uffef])[ \t]+(?=[{CJK}])", "", text)
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    body = "\n".join(paragraphs)
    sentences = split_sentences(body)
    clauses = split_clauses(sentences)
    slens = [han_len(s) for s in sentences] or [0]
    clens = [han_len(c) for c in clauses] or [0]
    total_han = han_len(body)

    four_clauses = [c for c in clauses if han_len(c) == 4]
    four_clause_pct = round(100 * len(four_clauses) / len(clauses), 1) if clauses else 0.0
    # Lower bound of character share from standalone four-char clauses.
    four_char_char_pct_lower = round(100 * len(four_clauses) * 4 / total_han, 1) if total_han else 0.0
    idiom_hits = {}
    for w in IDIOMS:
        n = body.count(w)
        if n:
            idiom_hits[w] = n
    # Rough estimate including embedded idioms: standalone chars + catalogued idioms in longer clauses.
    embedded = sum(n for w, n in idiom_hits.items())
    four_char_pct_est = round(100 * (len(four_clauses) * 4 + embedded * 4) / total_han, 1) if total_han else 0.0

    quotes = quote_count(body)
    bad_quotes = unannotated_quotes(body, quotes)
    bang = body.count("！") + body.count("!")
    tail = paragraphs[-1] if paragraphs else ""
    tail_bang = tail.count("！") + tail.count("!")

    hits = {}
    for cat, words in BANNED.items():
        found = [w for w in words if w in body]
        if found:
            hits[cat] = found

    kw = {}
    for k in keywords:
        if k:
            kw[k] = body.count(k)

    t = TARGETS[level]
    result = {
        "level": level,
        "chars_han": total_han,
        "paragraphs": len(paragraphs),
        "sentences": len(sentences),
        "avg_sentence_len": round(sum(slens) / len(slens), 1),
        "clauses": len(clauses),
        "avg_clause_len": round(sum(clens) / len(clens), 1),
        "short_clause_pct": round(100 * sum(1 for x in clens if x <= 6) / len(clens), 1),
        "long_clause_pct": round(100 * sum(1 for x in clens if x >= 15) / len(clens), 1),
        "four_char_clause_pct": four_clause_pct,
        "four_char_char_pct_lower": four_char_char_pct_lower,
        "four_char_pct_est_incl_embedded": four_char_pct_est,
        "catalogued_idiom_hits": idiom_hits,
        "quote_count": len(quotes),
        "quotes_without_explanation": bad_quotes,
        "exclamation": bang,
        "exclamation_in_last_paragraph": tail_bang,
        "banned_hits": hits,
        "same_head_runs": same_head_runs(sentences),
        "overlong_unpunctuated": long_unpunctuated(body),
        "paragraphs_without_info_proxy": info_units(paragraphs),
        "keyword_hits": kw,
        "targets": t,
    }
    return result


def verdict(r):
    t = r["targets"]
    msgs = []
    lo, hi = t["sent"]
    if not (lo <= r["avg_sentence_len"] <= hi):
        msgs.append(f"整句长 {r['avg_sentence_len']} 偏离目标 {lo}-{hi}")
    lo, hi = t["clause"]
    if not (lo <= r["avg_clause_len"] <= hi):
        msgs.append(f"分句长 {r['avg_clause_len']} 偏离目标 {lo}-{hi}")
    lo, hi = t["four"]
    if not (lo <= r["four_char_clause_pct"] <= hi):
        msgs.append(f"恰4字分句占比 {r['four_char_clause_pct']}% 偏离目标 {lo}-{hi}%（教材实测 9%-18%）")
    if r["quote_count"] > t["quote"]:
        msgs.append(f"引语 {r['quote_count']} 处超上限 {t['quote']}")
    if r["exclamation"] > t["bang"]:
        msgs.append(f"感叹号 {r['exclamation']} 个超上限 {t['bang']}")
    if r["exclamation_in_last_paragraph"]:
        msgs.append("结尾段出现感叹号（红线 R24）")
    if r["banned_hits"]:
        msgs.append("命中禁用词：" + "；".join(f"{k}={','.join(v)}" for k, v in r["banned_hits"].items()))
    if r["quotes_without_explanation"]:
        msgs.append(f"疑似无阐释引语 {len(r['quotes_without_explanation'])} 处（红线 R08，需人工确认）")
    if r["same_head_runs"]:
        msgs.append(f"连续同构句首 {len(r['same_head_runs'])} 组（红线 R06）")
    if r["overlong_unpunctuated"]:
        msgs.append(f">60 字无标点长句 {len(r['overlong_unpunctuated'])} 处（Q23）")
    if r["paragraphs_without_info_proxy"]:
        msgs.append("可能缺少具体信息单元的段：" + ",".join(map(str, r["paragraphs_without_info_proxy"])) + "（需人工确认）")
    return msgs


def main():
    ap = argparse.ArgumentParser(description="Wencai style audit")
    ap.add_argument("file", nargs="?", help="draft .txt; omit to read stdin")
    ap.add_argument("--keywords", default="", help="comma-separated 题眼词")
    ap.add_argument("--level", default="L2", choices=list(TARGETS))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8", errors="replace") as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    if not text.strip():
        print("ERROR: empty input")
        return 1

    kws = [k.strip() for k in re.split(r"[,，;；]", args.keywords) if k.strip()]
    r = audit(text, kws, args.level)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0

    print("=" * 56)
    print(f"文风体检  档位={r['level']}  汉字={r['chars_han']}  段={r['paragraphs']}  整句={r['sentences']}")
    print("=" * 56)
    print(f"平均整句长 {r['avg_sentence_len']} 字   （目标 {r['targets']['sent'][0]}-{r['targets']['sent'][1]}）")
    print(f"平均分句长 {r['avg_clause_len']} 字   （目标 {r['targets']['clause'][0]}-{r['targets']['clause'][1]}）")
    print(f"短分句≤6字 {r['short_clause_pct']}%   长分句≥15字 {r['long_clause_pct']}%")
    print(f"恰4字分句占比 {r['four_char_clause_pct']}%  （目标 {r['targets']['four'][0]}-{r['targets']['four'][1]}%，教材实测 9%-18%）")
    print(f"四字格字数占比 下限 {r['four_char_char_pct_lower']}% / 含嵌用估计 {r['four_char_pct_est_incl_embedded']}%  （教材估计 12%-20%）")
    if r["catalogued_idiom_hits"]:
        print("教材四字格命中：" + "、".join(f"{k}×{v}" for k, v in list(r["catalogued_idiom_hits"].items())[:12]))
    print(f"引语 {r['quote_count']} 处  感叹号 {r['exclamation']} 个（末段 {r['exclamation_in_last_paragraph']}）")
    if r["keyword_hits"]:
        print("题眼复现：" + "  ".join(f"{k}×{v}" for k, v in r["keyword_hits"].items()))
    print("-" * 56)
    msgs = verdict(r)
    if msgs:
        for m in msgs:
            print("  [!] " + m)
        print(f"\n共 {len(msgs)} 项待处理。参数只是提示，最终按 00-style-core.md §2 与档位人工判断。")
    else:
        print("  [OK] 量化指标全部落在目标区间，未命中禁用词。")
    print("=" * 56)
    return 0


if __name__ == "__main__":
    sys.exit(main())
