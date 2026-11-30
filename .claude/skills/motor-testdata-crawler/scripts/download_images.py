#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
download_images.py —— 批量下载页面图片并生成清单（图片型数据的第一步）。

设计意图：当测试数据以图片（数据表截图 / 拉力曲线图）形式给出时，
先把所有候选图片一次性下载到本地，再由具备视觉能力的 AI 逐张读图转录数据。
本脚本只负责"把图片抓全 + 建立清单"，不负责识别数值。

输入来源（三选一）：
  --recon recon.json      从 recon.py 的报告里取 candidate_images
  --urls-file urls.txt    每行一个图片 URL
  URL...                  直接在命令行给出图片 URL

用法：
  python download_images.py --recon recon.json --out-dir images/ [--only-likely] [--all]
  python download_images.py --urls-file urls.txt --out-dir images/
  python download_images.py https://a.com/x.png https://a.com/y.png --out-dir images/

输出：
  out-dir/                下载的图片文件
  out-dir/manifest.csv    清单：本地文件 ↔ 原始 URL ↔ alt/是否疑似测试数据 ↔ 尺寸/大小
  out-dir/manifest.json   同上，机器可读，供后续读图转录时引用
"""
import sys
import os
import re
import json
import csv
import hashlib
import argparse
from urllib.parse import urlparse

import requests

# 强制 UTF-8 输出，避免 Windows GBK 控制台对中文/符号报 UnicodeEncodeError
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    from PIL import Image  # 用于读取图片实际尺寸，判断是否为大图（更可能是数据表）
    HAS_PIL = True
except Exception:
    HAS_PIL = False

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def collect_targets(args):
    """汇总待下载的图片条目：[{url, alt, likely_testdata}, ...]"""
    targets = []
    if args.recon:
        with open(args.recon, "r", encoding="utf-8") as f:
            rep = json.load(f)
        for im in rep.get("candidate_images", []):
            if args.only_likely and not im.get("likely_testdata"):
                continue
            targets.append({
                "url": im["url"],
                "alt": im.get("alt", ""),
                "likely_testdata": im.get("likely_testdata", False),
            })
    if args.urls_file:
        with open(args.urls_file, "r", encoding="utf-8") as f:
            for line in f:
                u = line.strip()
                if u and not u.startswith("#"):
                    targets.append({"url": u, "alt": "", "likely_testdata": True})
    for u in args.urls:
        targets.append({"url": u, "alt": "", "likely_testdata": True})
    # 去重（按 url）
    seen, uniq = set(), []
    for t in targets:
        if t["url"] in seen:
            continue
        seen.add(t["url"])
        uniq.append(t)
    return uniq


def safe_name(url, idx):
    """由 URL 生成安全、唯一的本地文件名。"""
    path = urlparse(url).path
    base = os.path.basename(path) or "img"
    base = re.sub(r"[^\w.\-]", "_", base)
    if "." not in base:
        base += ".img"
    return f"{idx:03d}_{base}"


def main():
    ap = argparse.ArgumentParser(description="批量下载页面图片并生成清单")
    ap.add_argument("urls", nargs="*", help="图片 URL（可选）")
    ap.add_argument("--recon", help="recon.py 生成的 recon.json")
    ap.add_argument("--urls-file", help="每行一个图片 URL 的文本文件")
    ap.add_argument("--out-dir", default="images", help="图片输出目录")
    ap.add_argument("--only-likely", action="store_true",
                    help="仅下载 recon 标记为疑似测试数据的图片")
    ap.add_argument("--all", action="store_true",
                    help="下载全部候选图片（与 --only-likely 互斥，默认行为）")
    ap.add_argument("--min-bytes", type=int, default=0,
                    help="小于该字节数的图片跳过（过滤图标/占位图）")
    args = ap.parse_args()

    targets = collect_targets(args)
    if not targets:
        print("[!] 没有可下载的图片。请用 --recon / --urls-file / 直接给 URL。", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.out_dir, exist_ok=True)
    sess = requests.Session()
    sess.headers.update({"User-Agent": UA})

    rows = []
    ok = 0
    for idx, t in enumerate(targets):
        url = t["url"]
        row = {"index": idx, "url": url, "alt": t.get("alt", ""),
               "likely_testdata": t.get("likely_testdata", False),
               "local_file": "", "content_type": "", "bytes": 0,
               "width": "", "height": "", "sha1": "", "status": ""}
        try:
            r = sess.get(url, timeout=45)
            r.raise_for_status()
            data = r.content
            if len(data) < args.min_bytes:
                row["status"] = f"skip(<{args.min_bytes}B)"
                rows.append(row)
                continue
            fname = safe_name(url, idx)
            fpath = os.path.join(args.out_dir, fname)
            with open(fpath, "wb") as f:
                f.write(data)
            row["local_file"] = fname
            row["content_type"] = r.headers.get("Content-Type", "")
            row["bytes"] = len(data)
            row["sha1"] = hashlib.sha1(data).hexdigest()[:12]
            if HAS_PIL:
                try:
                    with Image.open(fpath) as im:
                        row["width"], row["height"] = im.size
                except Exception:
                    pass
            row["status"] = "ok"
            ok += 1
            print(f"  [{idx:03d}] OK  {fname}  ({len(data)//1024}KB)  {url}", file=sys.stderr)
        except Exception as e:
            row["status"] = f"error:{e.__class__.__name__}"
            print(f"  [{idx:03d}] ERR {url} -> {e}", file=sys.stderr)
        rows.append(row)

    # 写清单
    fields = ["index", "local_file", "url", "alt", "likely_testdata",
              "content_type", "bytes", "width", "height", "sha1", "status"]
    csv_path = os.path.join(args.out_dir, "manifest.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    json_path = os.path.join(args.out_dir, "manifest.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    print(f"\n[✓] 下载完成 {ok}/{len(targets)} 张 -> {args.out_dir}")
    print(f"    清单: {csv_path}")
    print(f"\n下一步：用 Read 工具逐张打开 manifest 中 likely_testdata=True 的图片，")
    print("        按 references/csv_schema.md 把数值转录进中间 JSON，再跑 normalize_to_csv.py")


if __name__ == "__main__":
    main()
