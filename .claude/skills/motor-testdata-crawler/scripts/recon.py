#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
recon.py —— 侦察并分类官网页面上的测试数据交付形态。

判断某个产品页的测试数据属于以下哪一类，并给出建议路径：
  1. html_table   —— 数据直接以 <table> 形式存在，可直接解析
  2. embedded_json —— 数据以内嵌 JSON / 接口数据形式存在，可直接解析
  3. images        —— 数据以图片（数据表截图或拉力曲线图）形式存在，需先下载再从图片提取
  4. manual        —— 未识别到明显测试数据，需人工查看

仅依赖 requests + lxml + pandas（环境已具备），无需 bs4/html5lib。

用法：
  python recon.py <url> [--out recon.json] [--dump-dir _recon_dump]

输出：
  - 终端打印可读摘要
  - recon.json：机器可读的分类报告（含各表格/JSON/图片候选及命中原因）
  - dump 目录：把疑似测试数据的 HTML 表格另存 CSV、内嵌 JSON 另存 .txt，供"直接路径"后续使用
"""
import sys
import os
import re
import json
import argparse
from io import StringIO
from urllib.parse import urljoin, urlparse

import requests
import pandas as pd
from lxml import html as lxml_html

# 强制 UTF-8 输出，避免 Windows GBK 控制台对中文/符号报 UnicodeEncodeError
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# 测试数据关键词（中英混合），用于判断某段内容是否像电机/桨测试数据
TESTDATA_KW = [
    "油门", "throttle", "推力", "拉力", "thrust", "转速", "rpm",
    "电流", "current", "电压", "voltage", "扭矩", "torque",
    "效率", "efficiency", "功率", "power", "温度", "temp",
    "kv", "gf", "g/w", "n·m", "n*m", "参数", "parameter",
    "测试", "test", "data", "载重", "pull",
]

# 图片文件名/alt 里出现这些词，更可能是测试数据图
IMG_HINT_KW = TESTDATA_KW + ["chart", "curve", "曲线", "图表", "table", "表", "spec"]

# 只有这些"图注类"父标签的文本才作为图片上下文（排除 body/div/section 等结构容器）
CAPTION_TAGS = {"figure", "figcaption", "caption", "td", "th", "dd", "dt",
                "span", "small", "p", "a", "b", "strong", "em", "label", "li"}

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def kw_hits(text):
    """返回命中的测试数据关键词列表（去重、小写匹配）。"""
    if not text:
        return []
    low = str(text).lower()
    hit = []
    for kw in TESTDATA_KW:
        if kw.lower() in low and kw not in hit:
            hit.append(kw)
    return hit


def fetch(url):
    """抓取页面，返回 (html_text, final_url)。自动处理编码。"""
    resp = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    resp.raise_for_status()
    # 优先用 apparent_encoding 纠正 GBK/UTF-8 混乱
    if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
        resp.encoding = resp.apparent_encoding
    return resp.text, resp.url


def find_tables(html_text):
    """用 pandas 解析所有 HTML 表格，标注是否像测试数据。"""
    out = []
    try:
        tables = pd.read_html(StringIO(html_text), flavor="lxml")
    except ValueError:
        return out  # 页面无表格
    except Exception as e:
        print(f"[warn] 表格解析异常: {e}", file=sys.stderr)
        return out
    for i, t in enumerate(tables):
        header_txt = " ".join(str(c) for c in t.columns)
        body_txt = " ".join(str(x) for x in t.head(3).values.flatten())
        hits = kw_hits(header_txt + " " + body_txt)
        out.append({
            "index": i,
            "rows": int(t.shape[0]),
            "cols": int(t.shape[1]),
            "header": [str(c) for c in list(t.columns)][:20],
            "kw_hits": hits,
            "looks_like_testdata": len(hits) >= 3,
            "_df": t,  # 内部使用，写 JSON 前会剔除
        })
    return out


def find_embedded_json(tree):
    """扫描 <script>，找出可能承载测试数据的内嵌 JSON / 状态数据。"""
    out = []
    for i, script in enumerate(tree.xpath("//script")):
        stype = (script.get("type") or "").lower()
        sid = (script.get("id") or "")
        txt = script.text_content() or ""
        if len(txt) < 80:
            continue
        is_json_type = stype in ("application/json", "application/ld+json")
        is_state = sid in ("__NEXT_DATA__",) or any(
            k in txt[:200] for k in ("__NUXT__", "__INITIAL_STATE__", "window.__DATA__", "__APP_DATA__")
        )
        hits = kw_hits(txt)
        # 只保留：明确的 json 脚本，或状态脚本，或命中关键词且像 JSON 结构
        looks_json = txt.lstrip()[:1] in ("{", "[") or "={" in txt[:60] or "=[" in txt[:60]
        if not (is_json_type or is_state or (len(hits) >= 3 and looks_json)):
            continue
        out.append({
            "index": i,
            "type": stype or None,
            "id": sid or None,
            "length": len(txt),
            "kw_hits": hits,
            "looks_like_testdata": (is_json_type or is_state or len(hits) >= 3),
            "_text": txt,  # 内部使用
        })
    return out


def find_images(tree, base_url):
    """收集页面上所有图片候选，标注是否像测试数据图。"""
    seen = set()
    out = []
    # img 标签的多种懒加载属性
    for img in tree.xpath("//img"):
        src = (img.get("src") or img.get("data-src") or img.get("data-original")
               or img.get("data-lazy-src") or "")
        if not src:
            # srcset 兜底
            srcset = img.get("srcset") or ""
            src = srcset.split(",")[0].split(" ")[0].strip() if srcset else ""
        if not src or src.startswith("data:"):
            continue
        abs_url = urljoin(base_url, src)
        if abs_url in seen:
            continue
        seen.add(abs_url)
        alt = img.get("alt") or ""
        cls = img.get("class") or ""
        # 上下文：只认"图注类"父标签（figure/figcaption/caption/td/p 等）且文本较短，
        # 不认 body/div/section 这类结构容器——否则整段正文会把 logo 等无关图污染成"疑似"
        parent_txt = ""
        p = img.getparent()
        if p is not None and p.tag in CAPTION_TAGS:
            ptxt = (p.text_content() or "").strip()
            if len(ptxt) <= 40:
                parent_txt = ptxt
        blob = " ".join([abs_url, alt, cls, parent_txt]).lower()
        likely = any(kw.lower() in blob for kw in IMG_HINT_KW)
        reason = [kw for kw in IMG_HINT_KW if kw.lower() in blob][:6]
        out.append({
            "url": abs_url,
            "alt": alt[:80],
            "class": cls[:60],
            "likely_testdata": likely,
            "reason": reason,
        })
    return out


def recommend(tables, jsons, images):
    """给出建议的提取路径。结构化数据优先于图片。"""
    if any(t["looks_like_testdata"] for t in tables):
        return "html_table"
    if any(j["looks_like_testdata"] for j in jsons):
        return "embedded_json"
    if any(im["likely_testdata"] for im in images):
        return "images"
    # 没有强信号，但页面有图片：仍可能是图片型，交给人工确认
    if images:
        return "images"
    return "manual"


def main():
    ap = argparse.ArgumentParser(description="侦察官网页面测试数据交付形态并分类")
    ap.add_argument("url", help="产品页 URL")
    ap.add_argument("--out", default="recon.json", help="分类报告输出路径")
    ap.add_argument("--dump-dir", default="_recon_dump",
                    help="疑似测试数据的表格/JSON 落盘目录")
    args = ap.parse_args()

    print(f"[*] 抓取: {args.url}", file=sys.stderr)
    html_text, final_url = fetch(args.url)
    tree = lxml_html.fromstring(html_text)
    title = (tree.findtext(".//title") or "").strip()

    tables = find_tables(html_text)
    jsons = find_embedded_json(tree)
    images = find_images(tree, final_url)
    rec = recommend(tables, jsons, images)

    os.makedirs(args.dump_dir, exist_ok=True)

    # 落盘疑似测试数据表格 → CSV
    for t in tables:
        if t["looks_like_testdata"]:
            fp = os.path.join(args.dump_dir, f"table_{t['index']}.csv")
            t["_df"].to_csv(fp, index=False, encoding="utf-8-sig")
            t["dumped_csv"] = fp
        t.pop("_df", None)

    # 落盘疑似测试数据 JSON → txt
    for j in jsons:
        if j["looks_like_testdata"]:
            fp = os.path.join(args.dump_dir, f"json_{j['index']}.txt")
            with open(fp, "w", encoding="utf-8") as f:
                f.write(j["_text"])
            j["dumped_txt"] = fp
        j.pop("_text", None)

    report = {
        "url": args.url,
        "final_url": final_url,
        "title": title,
        "recommendation": rec,
        "html_tables": tables,
        "embedded_json": jsons,
        "candidate_images": images,
        "counts": {
            "tables": len(tables),
            "tables_testdata": sum(t["looks_like_testdata"] for t in tables),
            "json_blobs": len(jsons),
            "images": len(images),
            "images_likely": sum(im["likely_testdata"] for im in images),
        },
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # 终端摘要
    c = report["counts"]
    print("\n========== 侦察结果 ==========")
    print(f"标题        : {title}")
    print(f"建议路径    : >>> {rec} <<<")
    print(f"表格        : {c['tables']} 个（疑似测试数据 {c['tables_testdata']} 个）")
    print(f"内嵌 JSON   : {c['json_blobs']} 段")
    print(f"图片        : {c['images']} 张（疑似测试数据 {c['images_likely']} 张）")
    print(f"报告        : {args.out}")
    print(f"落盘目录    : {args.dump_dir}")
    if rec == "images":
        print("\n下一步：python download_images.py --recon %s --out-dir images/ --only-likely" % args.out)
    elif rec in ("html_table", "embedded_json"):
        print("\n下一步：查看 %s 中落盘的 CSV/JSON，套 references/csv_schema.md 用 normalize_to_csv.py 规范化" % args.dump_dir)
    else:
        print("\n下一步：页面无明显测试数据，人工打开页面确认（可能为 JS 动态渲染，需浏览器）")


if __name__ == "__main__":
    main()
