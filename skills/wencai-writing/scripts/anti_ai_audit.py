# -*- coding: utf-8 -*-
"""AI 腔体检（wencai-writing v1.1）

规则化、可解释，不依赖任何检测器 API。输出 0-100 风险分与逐项证据。
分数越高越像批量生成的中文；目标：L1/L2 正文 ≤25 分，L3 ≤35 分。

用法：
    python anti_ai_audit.py 文稿.md
    type 文稿.txt | python anti_ai_audit.py
"""
import argparse
import re
import sys
from pathlib import Path
from statistics import pstdev

# A5 分条导语与元话语：AI 最爱用小标题式的「我来告诉你结构」
META = [
    "依据有三条", "归因很简单", "调整同样具体", "评估分三层", "评估固定为三层",
    "综上所述", "值得注意的是", "不难发现", "由此可见", "总而言之",
    "首先", "其次", "最后", "一方面", "另一方面", "第一条线是", "第二条线是",
    "第三条线是", "第一点", "第二点", "第三点", "主要体现在",
    "具体如下", "总的来说", "换句话说", "在此基础上",
]
# A7 政策套语 / 万能动词 / 空转修饰
CLICHE = [
    "持续推进", "不断推进", "深入推进", "延伸到", "延伸至", "向制造、医疗",
    "反复列出", "列为新职业", "赋能", "助力", "进一步", "显著提升",
    "日益", "背景下", "提供新的发展空间", "奠定坚实基础", "具有重要意义",
    "发挥着重要作用", "注入新的活力", "贡献力量", "书写新篇章",
]
# A8 判断句套路
JUDGE = ["而是", "不是", "变的是", "不变的是", "并非", "恰恰是", "本质上是"]
# A10 个体标记（有「我」在场、有时间感、有迟疑与限缩）
PERSONAL = [
    "我", "当时", "后来", "其实", "原先", "没想到", "倒是", "特意", "没那么多",
    "够不着", "心虚", "笨办法", "答不上来", "没变", "都看不懂", "说不清",
    "差在哪儿", "能不能", "怎么办", "都在身边", "不算白费", "走不通",
]
# A9 抽象名词（密度过高＝空转）
ABSTRACT = [
    "能力", "要求", "过程", "路径", "机制", "体系", "层面", "维度", "方向",
    "目标", "成效", "资源", "认知", "口径", "状态", "证据", "规划", "价值",
]
# A11 具体锚点
ANCHOR_RES = [
    r"(?:19|20)\d{2}\s*年?", r"\d+\s*[份条个门次项字年]", r"Python", r"C/C\+\+",
    r"损失函数", r"线代", r"概率", r"数据结构", r"人社部", r"就业指导中心",
    r"培养方案", r"岗位描述", r"版本工具", r"调试", r"〔待核",
]
CJK = "[\u4e00-\u9fff]"


def load(path):
    if path:
        text = Path(path).read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()
    pars = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("|") or s.startswith("**表"):
            continue
        if s.startswith("#"):
            s = re.sub(r"^#+\s*", "", s)
        s = s.replace("**", "").replace("`", "")
        if s:
            pars.append(s)
    return pars


def han_len(s):
    return len(re.findall(CJK, s))


def audit(pars):
    body = "\n".join(pars)
    total = max(han_len(body), 1)
    sentences = [s for s in re.split(r"[。！？!?]+", body) if han_len(s) >= 2]
    slens = [han_len(s) for s in sentences] or [0]
    sent_std = pstdev(slens) if len(slens) > 1 else 0.0
    para_sent_counts = [len(re.findall(r"[。！？!?]", p)) for p in pars if han_len(p) > 25]

    meta_hits = [(w, body.count(w)) for w in META if w in body]
    cliche_hits = [(w, body.count(w)) for w in CLICHE if w in body]
    judge_hits = {w: body.count(w) for w in JUDGE if body.count(w)}
    personal_hits = sum(body.count(w) for w in PERSONAL)
    abstract_hits = sum(body.count(w) for w in ABSTRACT)
    anchor_hits = sum(len(re.findall(p, body)) for p in ANCHOR_RES)

    # 同构段首：相邻两段前 4 字相同
    heads = [p[:4] for p in pars if han_len(p) > 25]
    same_start = sum(1 for a, b in zip(heads, heads[1:]) if a == b)

    # 三段式排比纲领：一句里 3 个以上 4-9 字逗号短语
    tri = 0
    for s in sentences:
        segs = [x for x in re.split(r"[，,、；;]", s) if 4 <= han_len(x) <= 9]
        # 含具体名词/数字/专名的列举是「信息」，不是空转排比，不计风险
        has_anchor = any(re.search(p, s) for p in ANCHOR_RES)
        if len(segs) >= 3 and not has_anchor:
            tri += 1

    personal_density = round(100 * personal_hits / total, 2)
    abstract_density = round(100 * abstract_hits / total, 2)
    para_uniform = (
        len(para_sent_counts) >= 4
        and pstdev(para_sent_counts) < 1.0
        and all(2 <= n <= 4 for n in para_sent_counts)
    )

    score = 0
    score += min(25, sum(n for _, n in meta_hits) * 6)
    score += min(20, same_start * 10)
    score += min(15, sum(judge_hits.get(w, 0) for w in ("而是", "变的是", "不变的是")) * 4)
    score += min(15, sum(n for _, n in cliche_hits) * 4)
    score += min(10, tri * 5)
    if sent_std < 12:
        score += 15
    elif sent_std < 18:
        score += 8
    if para_uniform:
        score += 5
    if personal_density < 1.0:
        score += 10
    elif personal_density < 1.8:
        score += 5
    if abstract_density > 3.0:
        score += 5
    if anchor_hits < 3:
        score += 5
    score = min(100, score)

    return {
        "score": score,
        "total_han": total,
        "paragraphs": len(pars),
        "sentences": len(sentences),
        "sent_mean": round(sum(slens) / len(slens), 1),
        "sent_std": round(sent_std, 1),
        "meta_hits": meta_hits,
        "cliche_hits": cliche_hits,
        "judge_hits": judge_hits,
        "tri_pattern": tri,
        "same_start": same_start,
        "para_uniform": para_uniform,
        "personal_per_100": personal_density,
        "abstract_per_100": abstract_density,
        "anchors": anchor_hits,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", help="文稿路径（md/txt）；不传则从 stdin 读")
    args = ap.parse_args()
    r = audit(load(args.file))

    print("=" * 60)
    print(f"AI 腔体检   风险分 {r['score']}/100   （越低越像人写的）")
    print("=" * 60)
    print(f"汉字 {r['total_han']}  段 {r['paragraphs']}  句 {r['sentences']}  "
          f"平均句长 {r['sent_mean']} 字  句长标准差 {r['sent_std']}")
    print(f"个体标记 {r['personal_per_100']} 处/百字   抽象名词 {r['abstract_per_100']} 处/百字   "
          f"具体锚点 {r['anchors']} 处")
    print("-" * 60)
    flags = []
    if r["meta_hits"]:
        flags.append(f"A5 分条导语/元话语 {r['meta_hits']}")
    if r["cliche_hits"]:
        flags.append(f"A7 政策套语/万能动词 {r['cliche_hits']}")
    if r["same_start"]:
        flags.append(f"A6 相邻同构段首 {r['same_start']} 处")
    if r["tri_pattern"]:
        flags.append(f"A2 三段式排比纲领 {r['tri_pattern']} 句")
    hot = {k: v for k, v in r["judge_hits"].items() if k in ("而是", "变的是", "不变的是")}
    if hot:
        flags.append(f"A8 判断句套路 {hot}")
    if r["sent_std"] < 12:
        flags.append(f"A9 句长过于均匀（标准差 {r['sent_std']}）")
    if r["para_uniform"]:
        flags.append("A9 段落句数过于整齐")
    if r["personal_per_100"] < 1.8:
        flags.append(f"A10 个体在场感不足（{r['personal_per_100']}/百字）")
    if r["anchors"] < 3:
        flags.append("A11 具体锚点不足")
    if flags:
        for f in flags:
            print("  [!] " + f)
    else:
        print("  未命中 AI 腔特征")
    print("-" * 60)
    if r["score"] <= 25:
        print("  判定：通过（≤25）。若仍被检测器判高，多为检测器误报或标红范围偏差。")
    elif r["score"] <= 45:
        print("  判定：偏高。优先删元话语、拆同构段首、补真实细节。")
    else:
        print("  判定：高风险。按 05-anti-ai-tone.md 的去化 SOP 重写开头与段首。")
    print("=" * 60)


if __name__ == "__main__":
    main()
