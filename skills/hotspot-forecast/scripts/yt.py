#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
YouTube 趋势采集 / 精确数据核验工具（走本地代理）

可用命令：
  search  <query> [--range week|today|month] [--limit N] [--hl zh-CN] [--gl US] [--json]
  trending [--queries a,b,c] [--range week] [--limit N] [--json]
  stats   <videoId|url> [--json]
  resolve <query>            # 搜索首条结果的精确数据（用于给预测对象取基准值）

说明：YouTube 已于 2025 年下线 Trending 榜单页（/feed/trending 返回空 tabs），
因此「热门」通过 InnerTube search + 时间窗过滤 + 播放量排序组合实现，
已实测参数有效。stats 使用 player 接口，返回精确到个位的播放量，用于预测复盘。

代理：默认 http://127.0.0.1:7897，可用 YT_PROXY 环境变量覆盖；失败会自动尝试直连。
"""

import argparse
import base64
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
CLIENT_VERSION = "2.20261023.01.00"

DEFAULT_QUERIES = (
    "AI 新闻,科技数码,搞笑,剧情演绎,美食,旅行 vlog,游戏实况,"
    "music video,news today,funny,shorts 爆款"
)

# sort by view count + upload date window（已实测：拼接 protobuf 有效）
SORT_VIEWCOUNT = b"CAMSAhAB"
WINDOW = {
    "today": b"EgQIAhAB",
    "week": b"EgQIAxAB",
    "month": b"EgQIBBAB",
    "year": b"EgQIBRAB",
}


def _b64(b):
    return base64.b64encode(b).decode().rstrip("=")


def build_sp(window="week"):
    return _b64(SORT_VIEWCOUNT + WINDOW.get(window, WINDOW["week"]))


def make_opener(proxy):
    handlers = [urllib.request.HTTPSHandler(
        context=_ssl_ctx())]
    if proxy:
        handlers.insert(0, urllib.request.ProxyHandler(
            {"http": proxy, "https": proxy}))
    return urllib.request.build_opener(*handlers)


def _ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


BOOTSTRAP = None


def bootstrap(op, proxy):
    """从 youtube.com 首页取 INNERTUBE_API_KEY（公开钥，随页面发布）。"""
    global BOOTSTRAP
    if BOOTSTRAP:
        return BOOTSTRAP
    html = get_text(op, "https://www.youtube.com/?hl=en&gl=US")
    if not html:
        raise RuntimeError("无法连接 YouTube（代理是否开启？）"
                           f" proxy={proxy}")
    key = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
    cv = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', html)
    if not key:
        raise RuntimeError("未能解析 INNERTUBE_API_KEY，页面结构可能变更")
    BOOTSTRAP = (key.group(1), cv.group(1) if cv else CLIENT_VERSION, html)
    return BOOTSTRAP


def get_text(op, url, headers=None):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
    if headers:
        h.update(headers)
    try:
        return op.open(urllib.request.Request(url, headers=h),
                       timeout=45).read().decode("utf-8", "ignore")
    except Exception:
        return None


def post_json(op, key, endpoint, body):
    url = (f"https://www.youtube.com/youtubei/v1/{endpoint}"
           f"?key={key}&prettyPrint=false")
    headers = {"Content-Type": "application/json", "User-Agent": UA,
               "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
    data = json.dumps(body).encode()
    raw = op.open(urllib.request.Request(
        url, data=data, headers=headers), timeout=60).read().decode("utf-8", "ignore")
    return json.loads(raw)


def collect(node, key, out):
    if isinstance(node, dict):
        if key in node:
            out.append(node[key])
        for v in node.values():
            collect(v, key, out)
    elif isinstance(node, list):
        for v in node:
            collect(v, key, out)


def plain(o):
    if isinstance(o, dict):
        if "runs" in o:
            return "".join(r.get("text", "") for r in o["runs"])
        if "simpleText" in o:
            return o["simpleText"]
    return ""


def num_of(s):
    m = re.search(r"([\d,\.]+)\s*(次观看|views)", str(s or "").replace(",", ""))
    if m:
        try:
            return int(float(m.group(1).replace(",", "")))
        except Exception:
            return None
    if isinstance(s, (int, float)):
        return int(s)
    return None


AGE_UNIT_DAYS = {"分钟": 1 / 1440, "小時": 1 / 24, "小时": 1 / 24,
                 "天": 1, "週": 7, "周": 7, "月": 30, "年": 365,
                 "second": 1 / 86400, "minute": 1 / 1440, "hour": 1 / 24,
                 "day": 1, "week": 7, "month": 30, "year": 365}

WINDOW_DAYS = {"today": 1, "week": 7, "month": 30, "year": 365}


def parse_age_days(s):
    """把 '17小时前' / '2 days ago' / '直播时间：18小时前' 解析为天数；无法解析返回 None。"""
    text = str(s or "")
    m = re.search(r"(\d+)\s*([^\s\d]+?)(?:前|ago)", text)
    if not m:
        return None
    n = int(m.group(1))
    unit = m.group(2)
    for k, v in AGE_UNIT_DAYS.items():
        if unit.endswith(k) or k in unit:
            return n * v
    return None


def within_window(row, window):
    """YouTube 的时间过滤不严格（会混入数年前的旧片），这里做二次过滤。"""
    age = parse_age_days(row.get("published"))
    if age is None:
        return True  # 无法解析（如 '直播时间' 无相对时间）时保留，交由人工判断
    return age <= WINDOW_DAYS.get(window, 7) * 1.05


def norm_video(v):
    return {
        "videoId": v.get("videoId", ""),
        "url": "https://www.youtube.com/watch?v=" + v.get("videoId", ""),
        "title": plain(v.get("title", {})),
        "channel": plain(v.get("ownerText", {})) or plain(v.get("longBylineText", {})),
        "published": plain(v.get("publishedTimeText", {})),
        "length": plain(v.get("lengthText", {})),
        "viewText": plain(v.get("viewCountText", {})) or plain(v.get("shortViewCountText", {})),
        "views": num_of(plain(v.get("viewCountText", {})) or plain(v.get("shortViewCountText", {}))),
    }


def cmd_search(args, op, key):
    args.query = args.target or args.query
    body = {
        "context": {"client": {"clientName": "WEB", "clientVersion": args.cv,
                               "hl": args.hl, "gl": args.gl}},
        "query": args.query,
        "params": build_sp(args.range),
    }
    d = post_json(op, key, "search", body)
    vids = []
    collect(d, "videoRenderer", vids)
    out = [norm_video(v) for v in vids]
    if not args.nostrict:
        out = [r for r in out if within_window(r, args.range)]
    return out[:args.limit]


def cmd_trending(args, op, key):
    rows = []
    for q in args.query_list:
        try:
            body = {
                "context": {"client": {"clientName": "WEB", "clientVersion": args.cv,
                                       "hl": args.hl, "gl": args.gl}},
                "query": q,
                "params": build_sp(args.range),
            }
            d = post_json(op, key, "search", body)
            vids = []
            collect(d, "videoRenderer", vids)
            for v in [norm_video(x) for x in vids][:args.limit]:
                v["source_query"] = q
                rows.append(v)
        except Exception as e:
            rows.append({"source_query": q, "error": repr(e)[:120]})
    rows = [r for r in rows if r.get("videoId")]
    if not args.nostrict:
        rows = [r for r in rows if within_window(r, args.range)]
    rows.sort(key=lambda r: (r.get("views") or 0), reverse=True)
    return rows[:args.limit]


def extract_id(s):
    s = s.strip()
    m = re.search(r"(?:v=|shorts/|youtu\.be/)([A-Za-z0-9_-]{11})", s)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    raise ValueError("无法识别 videoId: " + s)


def cmd_stats(args, op, key):
    vid = extract_id(args.target)
    body = {
        "context": {"client": {"clientName": "WEB", "clientVersion": args.cv,
                               "hl": args.hl, "gl": args.gl}},
        "videoId": vid,
        "contentCheckOk": True,
        "racyCheckOk": True,
    }
    d = post_json(op, key, "player", body)
    vd = d.get("videoDetails", {})
    md = d.get("microformat", {}).get("playerMicroformatRenderer", {})
    return {
        "videoId": vid,
        "url": "https://www.youtube.com/watch?v=" + vid,
        "title": vd.get("title"),
        "channel": vd.get("author"),
        "channelId": vd.get("channelId"),
        "views": int(vd.get("viewCount")) if vd.get("viewCount") else None,
        "likes": md.get("likeCount") and int(md.get("likeCount")),
        "comments": md.get("commentCount") and int(md.get("commentCount")),
        "publishDate": md.get("publishDate"),
        "uploadDate": md.get("uploadDate"),
        "durationSec": vd.get("lengthSeconds"),
        "category": md.get("category"),
        "fetchedAt": _now(),
    }


def cmd_resolve(args, op, key):
    body = {
        "context": {"client": {"clientName": "WEB", "clientVersion": args.cv,
                               "hl": args.hl, "gl": args.gl}},
        "query": args.target,
        "params": build_sp(args.range),
    }
    d = post_json(op, key, "search", body)
    vids = []
    collect(d, "videoRenderer", vids)
    if not vids:
        return {"query": args.target, "error": "no result"}
    top = norm_video(vids[0])
    st = cmd_stats(argparse.Namespace(target=top["videoId"]), op, key)
    st["search_rank_1"] = True
    st["matched_title"] = top["title"]
    return st


def _now():
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def emit(data, as_json):
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif isinstance(data, list):
        for r in data:
            print(f"{r.get('views', 0):>12,} | {r.get('published','')} | "
                  f"{r.get('title','')[:60]} | @{r.get('channel','')[:24]} | {r.get('url','')}")
    else:
        for k, v in data.items():
            print(f"{k:>14}: {v}")


def main():
    p = argparse.ArgumentParser(description="YouTube 热点采集 / 精确核验")
    p.add_argument("cmd", choices=["search", "trending", "stats", "resolve"])
    p.add_argument("target", nargs="?", help="query / videoId / url")
    p.add_argument("--query", default="")
    p.add_argument("--range", default="week", choices=list(WINDOW))
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--queries", default="")
    p.add_argument("--hl", default="zh-CN")
    p.add_argument("--gl", default="US")
    p.add_argument("--cv", default=CLIENT_VERSION)
    p.add_argument("--nostrict", action="store_true",
                   help="关闭时间窗二次过滤（默认开启，用于剔除 YouTube 漏出的旧视频）")
    p.add_argument("--proxy", default=None)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    if args.cmd == "trending":
        raw = args.queries or DEFAULT_QUERIES
        args.query_list = [x.strip() for x in raw.split(",") if x.strip()]

    import os
    proxy = args.proxy or os.environ.get("YT_PROXY") or "http://127.0.0.1:7897"
    candidates = [proxy, None] if proxy else [None]
    last = None
    for cand in candidates:
        try:
            op = make_opener(cand)
            key, cv, _ = bootstrap(op, cand)
            args.cv = cv
            handler = {
                "search": lambda: cmd_search(args, op, key),
                "trending": lambda: cmd_trending(args, op, key),
                "stats": lambda: cmd_stats(args, op, key),
                "resolve": lambda: cmd_resolve(args, op, key),
            }[args.cmd]
            emit(handler(), args.json)
            return
        except Exception as e:
            last = e
    print(f"[ERROR] 全部代理候选失败：{repr(last)}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
