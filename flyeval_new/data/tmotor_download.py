# -*- coding: utf-8 -*-
"""
T-MOTOR 官方商城(cn.tmotorhobby.com)电机详情图批量下载脚本
------------------------------------------------------------------
用途：
  枚举「电机」分类(category-184)下的全部商品，抓取每个商品的详情图
  （/images/日期/*.jpg），按「商品」归类到子文件夹，供后续离线分析
  （实测数据表都嵌在这些图片里）。

组织结构：
  tmotor_images/
    <goodsId>_<slug>/            每个商品一个子文件夹
      <日期>_<原文件名>.jpg      文件名保留上传日期，新图(如2025)通常是数据表
    manifest.csv                 商品清单：编号/中文名/链接/图片数/文件夹

用法：
  python tmotor_download.py
"""
import os, re, csv, sys, time, urllib.request, urllib.parse, html

# 控制台可能是 GBK，日志里含特殊字符(如 \xa0)会导致 print 崩溃，统一按 UTF-8 输出
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE = 'https://cn.tmotorhobby.com'
CATEGORY = '/category-184-b0-dianji.html'   # 电机分类
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(HERE, 'tmotor_images')

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
goods_re = re.compile(r'goods-(\d+)-([^"\'#]*)\.html', re.I)

# 详情图三种来源（都含实测数据表/工程图）；缩略图 thumb_img、6位月份目录 goods_img 不算详情图
IMG_PATTERNS = [
    re.compile(r'/images/\d{8}/\d+\.(?:jpg|jpeg|png)', re.I),           # 新版详情图
    re.compile(r'/bdimages/upload1/\d{8}/\d+\.(?:jpg|jpeg|png)', re.I),  # 旧版 UEditor 详情图
    re.compile(r'https?://img\.tmotor\.com/[A-Za-z0-9_./-]+\.(?:jpg|jpeg|png)', re.I),  # 外部CDN
]


def extract_images(page):
    """返回 [(完整URL, 本地文件名)]，按出现顺序去重"""
    out, seen = [], set()
    for pat in IMG_PATTERNS:
        for m in pat.finditer(page):
            p = m.group(0)
            if p in seen:
                continue
            seen.add(p)
            if p.startswith('http'):                      # 外部 CDN
                stem = re.sub(r'[^A-Za-z0-9_.-]', '_', p.split('//', 1)[1])
                out.append((p, 'cdn_' + stem[-60:]))
            elif p.startswith('/bdimages/'):              # 旧版：/bdimages/upload1/日期/名.jpg
                d, fn = p.strip('/').split('/')[-2:]
                out.append((BASE + p, f'bd{d}_{fn}'))
            else:                                         # 新版：/images/日期/名.jpg
                d, fn = p.strip('/').split('/')[-2:]
                out.append((BASE + p, f'{d}_{fn}'))
    return out


def fetch(url, binary=False, retries=3):
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            return data if binary else data.decode('utf-8', 'ignore')
        except Exception as e:
            if k == retries - 1:
                raise
            time.sleep(1.5)


def safe_slug(slug):
    """URL 解码后清洗成安全的文件夹名片段"""
    s = urllib.parse.unquote(slug)
    s = s.replace('+', '_')
    s = re.sub(r'[^0-9A-Za-z._-]', '', s)   # 去掉中文/空格/特殊符号
    return s[:40].strip('_') or 'item'


def product_name(page_html):
    """从 <title> 第一段取商品中文名"""
    m = re.search(r'<title>([^<]*)</title>', page_html, re.I)
    if not m:
        return ''
    title = html.unescape(m.group(1)).strip()
    return title.split('_')[0].strip()


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    print('抓取分类页 ...', BASE + CATEGORY)
    cat_html = fetch(BASE + CATEGORY)

    # 枚举商品（去重，保序）
    seen, goods = set(), []
    for m in goods_re.finditer(cat_html):
        gid, slug = m.group(1), m.group(2)
        if gid in seen:
            continue
        seen.add(gid)
        goods.append((gid, slug))
    print(f'共发现 {len(goods)} 个商品')

    manifest = []
    total_imgs = 0
    for i, (gid, slug) in enumerate(goods, 1):
        url = f'{BASE}/goods-{gid}-{slug}.html'
        try:
            page = fetch(url)
        except Exception as e:
            print(f'[{i}/{len(goods)}] {gid} 页面抓取失败: {e}')
            manifest.append({'goodsId': gid, 'name_cn': '', 'slug': slug,
                             'url': url, 'image_count': 0, 'folder': '', 'note': '页面失败'})
            continue

        name = product_name(page)
        imgs = extract_images(page)   # [(url, 本地名)]

        folder = f'{gid}_{safe_slug(slug)}'
        fdir = os.path.join(OUTDIR, folder)
        os.makedirs(fdir, exist_ok=True)

        ok = 0
        for url, local_name in imgs:
            local = os.path.join(fdir, local_name)
            if os.path.exists(local) and os.path.getsize(local) > 0:
                ok += 1
                continue
            try:
                blob = fetch(url, binary=True)
                with open(local, 'wb') as f:
                    f.write(blob)
                ok += 1
            except Exception as e:
                print(f'    图片失败 {url}: {e}')

        total_imgs += ok
        manifest.append({'goodsId': gid, 'name_cn': name, 'slug': slug,
                         'url': url, 'image_count': ok, 'folder': folder, 'note': ''})
        print(f'[{i}/{len(goods)}] {gid} {name} -> {folder} ({ok} 张)')

    # 写清单
    mpath = os.path.join(OUTDIR, 'manifest.csv')
    with open(mpath, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=['goodsId', 'name_cn', 'slug', 'url',
                                           'image_count', 'folder', 'note'])
        wr.writeheader()
        wr.writerows(manifest)

    print(f'\n完成：{len(goods)} 个商品，共下载 {total_imgs} 张图片')
    print(f'输出目录：{OUTDIR}')
    print(f'清单：{mpath}')


if __name__ == '__main__':
    sys.exit(main())
