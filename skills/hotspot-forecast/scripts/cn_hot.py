#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
中文社交媒体 / 搜索热榜采集（用于弥补抖音无开放接口的缺口）

可用命令：
  weibo  [--limit N] [--json]   # 微博热搜实时榜（含热度值 num）
  baidu  [--limit N] [--json]   # 百度热搜实时榜
  all    [--limit N] [--json]

抖音官方热榜接口已失效（iesdouyin hotsearch 返回 Url doesn't match，
douyin.com/hot 为纯 JS 渲染），故抖音侧数据请用 WebSearch 检索
「抖音热榜 今日」「热点宝」等聚合页面补充，并在报告中标注来源与抓取时间。
"""

import argparse
import html
import json
import re
import sys
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def get(url, referer):
    headers = {"User-Agent": UA, "Referer": referer,
               "Accept-Language": "zh-CN,zh;q=0.9"}
    return urllib.request.urlopen(
        urllib.request.Request(url, headers=headers), timeout=40
    ).read().decode("utf-8", "ignore")


def cmd_weibo(args):
    d = json.loads(get("https://weibo.com/ajax/side/hotSearch",
                       "https://weibo.com/"))
    rows = []
    for x in (d.get("data", {}).get("realtime") or [])[:args.limit]:
        rows.append({
            "source": "微博热搜",
            "rank": x.get("realpos"),
            "title": x.get("word"),
            "heat": x.get("num"),
            "label": x.get("label_name") or "",
            "url": "https://s.weibo.com/weibo?q=" + urllib.parse.quote(
                "#" + str(x.get("word")) + "#"),
        })
    return rows


def cmd_baidu(args):
    raw = get("https://top.baidu.com/board?tab=realtime",
              "https://top.baidu.com/")
    rows = []
    cards = re.findall(
        r'<div class="c-single-text-ellipsis">([^<]+)</div>'
        r'.*?<div class="hot-index[^"]*">\s*([0-9,]+)', raw, re.S)
    for i, (t, heat) in enumerate(cards[:args.limit]):
        rows.append({
            "source": "百度热搜",
            "rank": i + 1,
            "title": html.unescape(t.strip()),
            "heat": int(heat.replace(",", "")),
            "url": "https://www.baidu.com/s?wd=" + urllib.parse.quote(t.strip()),
        })
    if not rows:  # 结构降级：退化为提取所有 board 标题
        titles = re.findall(r'class="c-single-text-ellipsis">([^<]+)<', raw)
        for i, t in enumerate(titles[:args.limit]):
            rows.append({"source": "百度热搜", "rank": i + 1,
                         "title": html.unescape(t.strip()), "heat": None,
                         "url": "https://www.baidu.com/s?wd=" + urllib.parse.quote(t.strip())})
    return rows


def emit(data, as_json):
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    for r in data:
        print(f"[{r['source']}] {str(r.get('rank') or ''):>3} | "
              f"{str(r.get('heat') or ''):>9} | {str(r.get('title',''))[:60]}")


def main():
    p = argparse.ArgumentParser(description="中文社媒热榜采集")
    p.add_argument("cmd", choices=["weibo", "baidu", "all"])
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        if args.cmd == "weibo":
            emit(cmd_weibo(args), args.json)
        elif args.cmd == "baidu":
            emit(cmd_baidu(args), args.json)
        else:
            emit(cmd_weibo(args) + cmd_baidu(args), args.json)
    except Exception as e:
        print(f"[ERROR] {repr(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
