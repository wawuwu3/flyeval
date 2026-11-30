# -*- coding: utf-8 -*-
"""
store.tmotor.com（T-MOTOR 官方专业线商城）多旋翼电机测试数据爬虫
------------------------------------------------------------------
背景：现有生产库 UAVProp-10K...csv 里的 T-MOTOR(MN/U/P 系列)数据即来源于此站
     （已逐值比对确证）。本站测试数据为结构化 HTML 表格、且自带扭矩。

用途：爬取「多旋翼无人机电机」分类下的电机，解析为与现有库一致的 29 列格式；
     默认只输出现有库中不存在的「新型号」到 tmotor_store_new_testdata.csv，
     并打印 新增/已有 清单供核对（不改动生产库）。

用法：python tmotor_store_scraper.py
"""
import urllib.request, csv, re, os, sys, time, io
from html.parser import HTMLParser
from collections import Counter, OrderedDict

BASE = 'https://store.tmotor.com'
CATEGORY = BASE + '/cn/categorys/multi-rotor-drone-motor'
HERE = os.path.dirname(os.path.abspath(__file__))
EXISTING = os.path.join(HERE, 'UAVProp-10K.imputed_backup_clean.csv')
OUT = os.path.join(HERE, 'tmotor_store_new_testdata.csv')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36',
      'Accept-Language': 'zh-CN,zh;q=0.9'}

# 非电机项（云台/套装/桨夹等）过滤关键词
SKIP_KW = ('air-gear', 'gimbal', 'adapter', 'combo', 'quick-release', 'quick-attach', '/gb')
num_re = re.compile(r'(\d+(?:\.\d+)?)')
prop_re = re.compile(r'(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)')


def fetch(url, retries=3):
    for k in range(retries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode('utf-8', 'ignore')
        except Exception:
            if k == retries - 1: raise
            time.sleep(2)


class TP(HTMLParser):
    def __init__(s):
        super().__init__(); s.tables=[]; s.cur=s.row=s.cell=None
    def handle_starttag(s,t,a):
        d=dict(a)
        if t=='table': s.cur=[]
        elif t=='tr' and s.cur is not None: s.row=[]
        elif t in('td','th') and s.row is not None:
            s.cell={'text':'','rs':int(d.get('rowspan','1') or 1),'cs':int(d.get('colspan','1') or 1)}
    def handle_data(s,d):
        if s.cell is not None: s.cell['text']+=d.strip()
    def handle_endtag(s,t):
        if t in('td','th') and s.cell is not None: s.row.append(s.cell); s.cell=None
        elif t=='tr' and s.row is not None: s.cur.append(s.row); s.row=None
        elif t=='table' and s.cur is not None: s.tables.append(s.cur); s.cur=None


def expand(tbl):
    """展开 rowspan/colspan 为规整网格"""
    grid=[]; pending={}
    for row in tbl:
        out=[]; ci=0
        def place():
            nonlocal ci
            while ci in pending: out.append(pending[ci][0]); ci+=1
        place()
        for c in row:
            for _ in range(c['cs']):
                out.append(c['text'])
                if c['rs']>1: pending[ci]=[c['text'], c['rs']]
                ci+=1; place()
        pending={k:[t,r-1] for k,(t,r) in pending.items() if r-1>0}
        grid.append(out)
    return grid


def techspecs(tbl):
    flat={}
    for row in tbl:
        cells=[c['text'] for c in row]
        for i in range(0, len(cells)-1, 2):
            if cells[i]: flat[cells[i]] = cells[i+1]
    def g(key):
        for k,v in flat.items():
            if key in k: return v
        return ''
    return {
        'kv': (num_re.search(g('KV值')).group(1) if g('KV值') else ''),
        'weight': g('电机重量'),
        'resistance': (num_re.search(g('相间内阻')).group(1) if g('相间内阻') else ''),
        'max_current': g('最大电流'),
        'max_power': (g('最大持续功率') or g('最大功率')),
    }


def parse_product(html):
    """返回该产品的行列表(29列dict) + 型号计数"""
    p = TP(); p.feed(html)
    spec_by_kv = {}
    test_grid = None
    for tbl in p.tables:
        txt = ' '.join(c['text'] for r in tbl for c in r)
        if '油门' in txt and '拉力' in txt and '转速' in txt:   # 放宽:油门(点)/拉力/转速
            test_grid = expand(tbl)
        elif 'KV值' in txt and '相间内阻' in txt:
            sp = techspecs(tbl)
            if sp['kv']: spec_by_kv[sp['kv']] = sp
    if not test_grid: return []
    header = test_grid[0]
    idx = {name:i for i,name in enumerate(header)}
    def col(row,key):
        for h,i in idx.items():
            if key in h and i < len(row): return row[i]
        return ''
    def isnum(x): return bool(re.fullmatch(r'\d+(?:\.\d+)?', x.strip()))

    rows=[]
    for r in test_grid[1:]:
        model=col(r,'型号'); prop=col(r,'桨')
        if not re.fullmatch(r'\d+(?:\.\d+)?%', col(r,'油门').strip()): continue   # 过滤表尾"注："行
        if not (isnum(col(r,'电压')) and isnum(col(r,'转速')) and isnum(col(r,'拉力'))): continue
        if 'KV' not in model.upper(): continue
        # 修正单元格文本拼接丢失的空格：型号与 KV 之间补空格、去多余连字符、折叠空格
        model = re.sub(r'\s+', ' ', model).strip()
        model = re.sub(r'(?<=\S)(KV\s*\d)', r' \1', model, flags=re.I)
        model = model.replace('- ', ' ')                 # "U12 II- KV60" -> "U12 II KV60"
        model = re.sub(r'\s+', ' ', model).strip()
        kvm=re.search(r'KV\s*(\d+)', model, re.I)
        kv=kvm.group(1) if kvm else ''
        sp=spec_by_kv.get(kv, {})
        thr=float(num_re.search(col(r,'油门')).group(1)); v=round(thr/100.0,4)
        temp=(num_re.search(col(r,'温度')).group(1) if col(r,'温度') and num_re.search(col(r,'温度')) else '')
        rpm=col(r,'转速'); tq=col(r,'扭矩')
        pd=pp=''; m=prop_re.search(prop)
        if m: pd,pp=f'{float(m.group(1)):g}',f'{float(m.group(2)):g}'
        rows.append({
            '型号': f'T-MOTOR {model}'.strip(), '电压': col(r,'电压'), '重量': sp.get('weight',''),
            '最大电流': sp.get('max_current',''), '最大功率': sp.get('max_power',''),
            '螺旋桨': prop.replace('x','X').replace('*','X'), '油门点': f'{v:g}',
            '电流 (A)': col(r,'电流'), '功率 (W)': col(r,'功率'), '转速': rpm,
            '扭矩 (N*m)': tq, '拉力 (g)': col(r,'拉力'), '力效 (g/W)': col(r,'力效'),
            '电机温度 ': temp, '电阻（毫欧）': (f"{float(sp['resistance'])}" if sp.get('resistance') else ''),
            '油门点_原始数值': str(v), '油门点_统一0到1': str(v), '油门点_补全0到1': str(v),
            '油门点_补全来源': 'original_normalized',
            '转速_原始数值': (f'{float(rpm)}' if isnum(rpm) else ''), '转速_统一rpm': (f'{float(rpm)}' if isnum(rpm) else ''),
            '扭矩_原始_Nm': tq, '扭矩_补全_Nm': tq, '扭矩_补全来源': ('original' if tq else ''),
            '螺旋桨直径_in': pd, '螺距_in': pp, '桨叶数_估计': '2',
            '电机KV_解析': (f'{float(kv)}' if kv else ''), '特征缺失提示': '',
        })
    return rows


def norm(model):
    """型号归一化用于去重比对：统一罗马数字/希腊字母、去所有非字母数字、小写。
    解决官网(希腊ΙΙΙ/连字符)与现有库(罗马Ⅲ/空格)的写法差异导致的假新增。"""
    s = model.replace('T-MOTOR', '')
    for a, b in [('Ⅰ','I'),('Ⅱ','II'),('Ⅲ','III'),('Ⅳ','IV'),('Ⅴ','V'),
                 ('Ι','I'),('Ⅵ','VI')]:   # 末尾 Ι 为希腊大写iota(U+0399)
        s = s.replace(a, b)
    return re.sub(r'[^0-9A-Za-z]', '', s).lower()


def main():
    with open(EXISTING, encoding='utf-8-sig', newline='') as f:
        FIELDS = next(csv.reader(f))
    existing = {norm(r['型号']) for r in csv.DictReader(open(EXISTING, encoding='utf-8-sig'))}

    print('抓取分类页 ...')
    cat = fetch(CATEGORY)
    urls = []
    seen = set()
    for m in re.finditer(r'product/[A-Za-z0-9-]+\.html', cat):
        u = m.group(0)
        if u in seen: continue
        seen.add(u)
        low = u.lower()
        if any(k in low for k in SKIP_KW): continue          # 跳过非电机
        urls.append(BASE + '/cn/' + u)
    print(f'电机产品数: {len(urls)}')

    all_rows, model_status = [], OrderedDict()
    for i, u in enumerate(urls, 1):
        slug = u.rsplit('/',1)[-1]
        try:
            rows = parse_product(fetch(u))
        except Exception as e:
            print(f'  [{i}/{len(urls)}] {slug} 失败: {e}'); continue
        if not rows:
            print(f'  [{i}/{len(urls)}] {slug}: 未解析到测试表'); continue
        for md in sorted(set(r['型号'] for r in rows)):
            n = sum(1 for r in rows if r['型号']==md)
            is_new = norm(md) not in existing
            model_status[md] = ('新增' if is_new else '已有', n)
        all_rows.extend(rows)
        print(f'  [{i}/{len(urls)}] {slug}: {len(rows)}行 / 型号 {sorted(set(r["型号"] for r in rows))}')

    # 跨页去重（如 P80 pin/without-pin 为同一电机数据）：按 归一化型号+桨+油门 去重
    seen_key, dedup = set(), []
    for r in all_rows:
        k = (norm(r['型号']), r['螺旋桨'], r['油门点'])
        if k in seen_key: continue
        seen_key.add(k); dedup.append(r)
    dropped = len(all_rows) - len(dedup)
    all_rows = dedup

    new_rows = [r for r in all_rows if norm(r['型号']) not in existing]
    print(f'(跨页去重丢弃重复行: {dropped})')
    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS); wr.writeheader(); wr.writerows(new_rows)

    print('\n================ 汇总 ================')
    print(f'解析总行数: {len(all_rows)} | 新增(写入): {len(new_rows)} | 已有(跳过): {len(all_rows)-len(new_rows)}')
    print('--- 新增型号 ---')
    for md,(st,n) in model_status.items():
        if st=='新增': print(f'  + {md}: {n}行')
    print('--- 已有型号(未写入) ---')
    for md,(st,n) in model_status.items():
        if st=='已有': print(f'    {md}: {n}行')
    print(f'\n输出: {OUT}')


if __name__ == '__main__':
    sys.exit(main())
