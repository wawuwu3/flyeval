# -*- coding: utf-8 -*-
"""
按官网权威分类，从全量凯越数据中拆出「仅多旋翼」作为选型库活动数据，并重建生产库。

数据流：
  kaiyue_motor_testdata.csv (全量90型号,带电调,爬虫产出)  --拆分-->
     kaiyue_multirotor_testdata.csv   = 多旋翼(活动源，供合并/建模)   [后缀 MR]
     kaiyue_fixedwing_testdata.csv    = 固定翼(单独存档)              [后缀 FP]
     kaiyue_vtol_evtol_testdata.csv   = VTOL+载人eVTOL(存档)         [后缀 HM/EX/LE/ML]
  生产库 UAVProp-10K...csv：删除全部旧 KY 行，追加新的多旋翼行(带电调桨名)，其余品牌原样保留。

官网系列 ↔ 型号后缀 一一对应(已用 /data/{series}-testdata.json 映射核实)：
  多旋翼 MR(10) / 固定翼 FP(21) / VTOL·eVTOL HM+EX+LE+ML(59)。
"""
import csv, os, shutil, io

D = os.path.dirname(os.path.abspath(__file__))
FULL = os.path.join(D, 'kaiyue_motor_testdata.csv')          # 全量(爬虫产出)
MR_OUT = os.path.join(D, 'kaiyue_multirotor_testdata.csv')   # 多旋翼活动源
FW_OUT = os.path.join(D, 'kaiyue_fixedwing_testdata.csv')    # 固定翼存档
VE_OUT = os.path.join(D, 'kaiyue_vtol_evtol_testdata.csv')   # VTOL/eVTOL存档
PROD = os.path.join(D, 'UAVProp-10K.imputed_backup_clean.csv')
PROD_BAK = PROD + '.backup_beforeescfilter_20260713'

out = io.StringIO()
def w(*a): print(*a, file=out)

def suffix(model):
    return model.strip().split()[-1].upper() if model.strip() else ''

# ---------- 读全量并按后缀拆分 ----------
with open(FULL, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); h = next(r); rows = list(r)
assert all(len(x) == 29 for x in rows), '全量数据存在非29列行，终止'

mr, fw, ve = [], [], []
mr_m, fw_m, ve_m = set(), set(), set()
for row in rows:
    suf = suffix(row[0])
    if suf == 'MR':   mr.append(row); mr_m.add(row[0])
    elif suf == 'FP': fw.append(row); fw_m.add(row[0])
    else:             ve.append(row); ve_m.add(row[0])

w('=== 全量拆分 ===')
w(f'全量: {len(rows)}行 | 多旋翼MR: {len(mr_m)}型号 {len(mr)}行 | 固定翼FP: {len(fw_m)}型号 {len(fw)}行 | VTOL/eVTOL: {len(ve_m)}型号 {len(ve)}行')
assert len(mr_m) == 10, f'多旋翼型号数应为10，实为{len(mr_m)}'
assert len(fw_m) == 21, f'固定翼型号数应为21，实为{len(fw_m)}'
assert len(ve_m) == 59, f'VTOL/eVTOL型号数应为59，实为{len(ve_m)}'

def write_csv(path, rows_):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.writer(f); wr.writerow(h); wr.writerows(rows_)
write_csv(MR_OUT, mr); write_csv(FW_OUT, fw); write_csv(VE_OUT, ve)
w(f'已写: {os.path.basename(MR_OUT)}({len(mr)}行) / {os.path.basename(FW_OUT)}({len(fw)}行) / {os.path.basename(VE_OUT)}({len(ve)}行)')
w('多旋翼(活动)桨+电调组合:')
for m in sorted(set((x[0], x[5]) for x in mr)):
    w(f'   {m[0]} | {m[1]}')

# ---------- 重建生产库：删除全部旧 KY 行，追加新多旋翼行 ----------
with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); ph = next(r); prod_rows = list(r)
assert ph == h, '生产库表头与源档不一致，终止'
non_ky = [x for x in prod_rows if not x[0].startswith('KY ')]
dropped = len(prod_rows) - len(non_ky)
shutil.copy2(PROD, PROD_BAK)
w('')
w('生产库已备份 ->', os.path.basename(PROD_BAK))
new_prod = non_ky + mr   # 其他品牌 + 新多旋翼(带电调)
with open(PROD, 'w', encoding='utf-8-sig', newline='') as f:
    wr = csv.writer(f); wr.writerow(ph); wr.writerows(new_prod)

# ---------- 核对 ----------
with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); h2 = next(r); rows2 = list(r)
ky_left = [x for x in rows2 if x[0].startswith('KY ')]
w('=== 生产库重建 ===')
w(f'重建前:{len(prod_rows)}行 | 删除旧KY:{dropped} | 追加多旋翼:{len(mr)} | 重建后:{len(rows2)}')
w(f'核对: 表头一致{h2==ph} 全29列{all(len(x)==29 for x in rows2)} BOM{open(PROD,"rb").read(3)==b"\xef\xbb\xbf"}')
w(f'库中KY行:{len(ky_left)} 型号数:{len(set(x[0] for x in ky_left))}(应10) 均MR:{all(suffix(x[0])=="MR" for x in ky_left)}')
# 其他品牌未受影响
from collections import Counter
def brand(m): return 'KY' if m.startswith('KY ') else ('T-MOTOR' if m.startswith('T-MOTOR') else '其他')
w('品牌分布: ' + ', '.join(f'{k}:{v}' for k,v in Counter(brand(x[0]) for x in rows2).items()))

open(os.path.join(D, 'kaiyue_filter_log.txt'), 'w', encoding='utf-8').write(out.getvalue())
print('OK prod_after=%d dropped_ky=%d mr=%d fw=%d ve=%d' % (len(rows2), dropped, len(mr), len(fw), len(ve)))
