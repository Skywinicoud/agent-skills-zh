#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Bilibili 热点采集 / 精确数据核验工具（无需代理，国内直连）

可用命令：
  popular  [--limit N] [--json]                 # 综合热门视频榜（含播放/弹幕/评论数）
  search   <关键词> [--order click|pubdate] [--limit N] [--json]
  hotwords [--limit N] [--json]                 # B站搜索热词（square 接口）
  stat     <bvid|avid|url> [--json]             # 精确：播放/弹幕/点赞/投币/收藏/分享/评论

说明：B站 wbi 签名接口（如 ranking/v2）会返回 -352，本脚本一律避开，只用已实测可用的接口。
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
import uuid

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
API = "https://api.bilibili.com"


def _headers():
    return {
        "User-Agent": UA,
        "Referer": "https://www.bilibili.com/",
        "Accept": "application/json, text/plain, */*",
        "Cookie": f"buvid3={uuid.uuid4()}infoc; b_nut=1",
    }


def get(path, params=None):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=_headers())
    raw = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    return json.loads(raw)


def clean(s):
    return re.sub(r"<[^>]+>", "", str(s or "")).strip()


def cmd_popular(args):
    out = []
    pn = 1
    while len(out) < args.limit:
        d = get("/x/web-interface/popular", {"ps": 50, "pn": pn})
        if d.get("code") != 0:
            print(f"[warn] popular 返回 {d.get('code')} {d.get('message')}", file=sys.stderr)
            break
        lst = d.get("data", {}).get("list", [])
        if not lst:
            break
        for v in lst:
            st = v.get("stat", {})
            out.append({
                "bvid": v.get("bvid"),
                "title": v.get("title"),
                "owner": v.get("owner", {}).get("name"),
                "tname": v.get("tname"),
                "pubdate": v.get("pubdate"),
                "views": st.get("view"),
                "danmaku": st.get("danmaku"),
                "reply": st.get("reply"),
                "favorite": st.get("favorite"),
                "coins": st.get("coin"),
                "likes": st.get("like"),
                "url": f"https://www.bilibili.com/video/{v.get('bvid')}",
            })
        pn += 1
        if pn > 4:
            break
    return out[:args.limit]


def cmd_search(args):
    d = get("/x/web-interface/search/type", {
        "search_type": "video",
        "keyword": args.target,
        "order": args.order,
        "page": 1,
    })
    if d.get("code") != 0:
        return {"error": f"{d.get('code')} {d.get('message')}", "query": args.target}
    rows = []
    for v in (d.get("data", {}).get("result") or [])[:args.limit]:
        rows.append({
            "bvid": v.get("bvid"),
            "title": clean(v.get("title")),
            "author": v.get("author"),
            "pubdate": v.get("pubdate"),
            "views": v.get("play"),
            "danmaku": v.get("video_review"),
            "likes": v.get("like"),
            "url": f"https://www.bilibili.com/video/{v.get('bvid')}",
        })
    return rows


def cmd_hotwords(args):
    try:
        d = get("/x/web-interface/search/square", {"limit": args.limit})
    except Exception as e:
        return {"error": repr(e)[:120]}
    if d.get("code") != 0:
        return {"error": f"{d.get('code')} {d.get('message')}"}
    rows = []
    for t in (d.get("data", {}).get("trending", {}).get("list") or [])[:args.limit]:
        rows.append({"keyword": t.get("keyword"),
                     "heat_score": t.get("heat_score"),
                     "position": t.get("position")})
    return rows


def extract_bvid(s):
    m = re.search(r"(BV[0-9A-Za-z]{10})", s)
    if m:
        return m.group(1)
    if re.fullmatch(r"\d+", s.strip()):
        return {"aid": int(s.strip())}
    raise ValueError("无法识别 bvid/avid: " + s)


def cmd_stat(args):
    ident = extract_bvid(args.target)
    if isinstance(ident, dict):
        d = get("/x/web-interface/view", ident)
    else:
        d = get("/x/web-interface/view", {"bvid": ident})
    if d.get("code") != 0:
        return {"error": f"{d.get('code')} {d.get('message')}"}
    data = d["data"]
    st = data.get("stat", {})
    import datetime
    pub = data.get("pubdate")
    return {
        "bvid": data.get("bvid"),
        "aid": data.get("aid"),
        "title": data.get("title"),
        "owner": data.get("owner", {}).get("name"),
        "tname": data.get("tname"),
        "pubdate": datetime.datetime.fromtimestamp(pub).strftime("%Y-%m-%d %H:%M:%S") if pub else None,
        "views": st.get("view"),
        "danmaku": st.get("danmaku"),
        "reply": st.get("reply"),
        "favorite": st.get("favorite"),
        "coins": st.get("coin"),
        "shares": st.get("share"),
        "likes": st.get("like"),
        "url": f"https://www.bilibili.com/video/{data.get('bvid')}",
    }


def emit(data, as_json):
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif isinstance(data, list):
        for r in data:
            if "title" in r:
                print(f"{r.get('views', 0):>12,} | {str(r.get('pubdate','')):>10} | "
                      f"{str(r.get('title',''))[:52]} | @{r.get('owner') or r.get('author','')} | {r.get('url','')}")
            else:
                print(json.dumps(r, ensure_ascii=False))
    elif isinstance(data, dict) and data.get("error"):
        print("[ERROR]", data, file=sys.stderr)
    else:
        for k, v in data.items():
            print(f"{k:>12}: {v}")


def main():
    p = argparse.ArgumentParser(description="Bilibili 热点采集 / 精确核验")
    p.add_argument("cmd", choices=["popular", "search", "hotwords", "stat"])
    p.add_argument("target", nargs="?")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--order", default="click", choices=["click", "pubdate"])
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    fn = {"popular": lambda: cmd_popular(args),
          "search": lambda: cmd_search(args),
          "hotwords": lambda: cmd_hotwords(args),
          "stat": lambda: cmd_stat(args)}[args.cmd]
    try:
        emit(fn(), args.json)
    except Exception as e:
        print(f"[ERROR] {repr(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
