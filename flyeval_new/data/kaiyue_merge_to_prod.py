# -*- coding: utf-8 -*-
"""
把凯越实测数据 kaiyue_motor_testdata.csv(3695行) 安全合并进生产库
UAVProp-10K.imputed_backup_clean.csv，为 eval/design 页提供真实油门-拉力曲线点。

安全措施：先备份、表头/列数校验、型号碰撞检查(不得与库内已有型号冲突)、只追加、核对。
数据修正：抓取时 8 个大功率/ML 电机的 kg 被误写为 g(如 '10.38g' 实为 10.38kg)，
         凡重量数值 <100 一律 ×1000 还原；同时回写修正后的源档(各自备份)。

⚠ 生产库 CSV 直接以追加方式写入，运行前请确认已提交或已备份。
"""
import csv, os, shutil, re, io

D = os.path.dirname(os.path.abspath(__file__))
PROD = os.path.join(D, 'UAVProp-10K.imputed_backup_clean.csv')
SRC = os.path.join(D, 'kaiyue_motor_testdata.csv')
PROD_BAK = PROD + '.backup_kaiyue_20260713'
SRC_BAK = SRC + '.backup_prefix_20260713'
WEIGHT_COL = 2   # 第3列 '重量'

out = io.StringIO()
def w(*a): print(*a, file=out)

def norm(m):
    """近似 PHP ee_norm_key：小写，去空格/-/_/‽*x×。"""
    s = m.lower()
    for ch in [' ', '-', '_', '/', '\\', '*', 'x', '×']:
        s = s.replace(ch, '')
    return s

def fix_weight_cell(val):
    """kg 误写为 g 的修正：数值<100 视为 kg，×1000 还原为克。返回(新值, 是否修正)。"""
    m = re.search(r'(\d+(?:\.\d+)?)', val)
    if not m:
        return val, False
    n = float(m.group(1))
    if 0 < n < 100:
        return f'{n*1000:g}g', True
    return val, False

# ---------- 读取 ----------
with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); prod_h = next(r); prod_rows = list(r)
with open(SRC, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); src_h = next(r); src_rows = list(r)

assert prod_h == src_h, '表头不一致，终止'
assert all(len(x) == 29 for x in src_rows), '凯越数据存在非29列行，终止'
w('表头一致: True | 生产库行数:', len(prod_rows), '| 凯越行数:', len(src_rows))

# ---------- 重量单位修正 ----------
fixed_models = {}
for row in src_rows:
    new, changed = fix_weight_cell(row[WEIGHT_COL])
    if changed:
        fixed_models.setdefault(row[0], (row[WEIGHT_COL], new))
        row[WEIGHT_COL] = new
w('重量单位修正型号数:', len(fixed_models))
for md, (old, new) in fixed_models.items():
    w(f'   {md}: {old} -> {new}')

# ---------- 碰撞检查 ----------
prod_model_norms = set(norm(x[0]) for x in prod_rows)
src_model_names = sorted(set(x[0] for x in src_rows))
collide = [m for m in src_model_names if any(norm(m) in pm or pm in norm(m) for pm in prod_model_norms if pm)]
w('凯越型号数:', len(src_model_names), '| 与库碰撞(应为空):', collide)
assert not collide, f'检测到碰撞 {collide}，终止合并'

# ---------- 回写修正后的源档(备份原始) ----------
shutil.copy2(SRC, SRC_BAK)
with open(SRC, 'w', encoding='utf-8-sig', newline='') as f:
    wr = csv.writer(f); wr.writerow(src_h); wr.writerows(src_rows)
w('已回写修正后源档，原档备份 ->', os.path.basename(SRC_BAK))

# ---------- 备份生产库并追加 ----------
shutil.copy2(PROD, PROD_BAK)
w('生产库已备份 ->', os.path.basename(PROD_BAK))
with open(PROD, 'a', encoding='utf-8', newline='') as f:
    wr = csv.writer(f)   # 默认 lineterminator=\r\n
    wr.writerows(src_rows)

# ---------- 核对 ----------
with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); h2 = next(r); rows2 = list(r)
w('合并后表头仍一致:', h2 == prod_h)
w('合并后总行数:', len(rows2), '(应为', len(prod_rows) + len(src_rows), ')')
w('全部29列:', all(len(x) == 29 for x in rows2))
w('BOM仍在:', open(PROD, 'rb').read(3) == b'\xef\xbb\xbf')

# 校验：随机核对一个凯越型号能被 PHP 口径匹配(remodel剥KY前缀 vs CSV含KY)
def ee_norm(v):
    v = v.lower()
    for ch in [' ', '-', '_', '/', '\\', '*', 'x', '×']:
        v = v.replace(ch, '')
    return v
sample_prod = ee_norm('C10615 65KV HM')   # remodel MotorModel(已剥KY)
sample_csv = ee_norm('KY C10615 65KV HM')  # CSV 型号(含KY)
w('匹配自检: remodel型号子串 in CSV型号 =', sample_prod in sample_csv, f'({sample_prod} ⊂ {sample_csv})')

# 数值合法性抽查
d2 = list(csv.DictReader(open(PROD, encoding='utf-8-sig')))
ky_added = [x for x in d2 if x['型号'].startswith('KY ')]
w('库中 KY 开头行数:', len(ky_added))
bad = 0
for x in ky_added:
    for c in ['拉力 (g)', '电压', '电流 (A)', '转速']:
        v = x[c].strip()
        if v:
            try: float(v)
            except: bad += 1
w('凯越行数值非法数:', bad)

open(os.path.join(D, 'kaiyue_merge_log.txt'), 'w', encoding='utf-8').write(out.getvalue())
print('OK prod_rows_after=%d ky_added=%d weight_fixed=%d bad=%d' % (len(rows2), len(ky_added), len(fixed_models), bad))
