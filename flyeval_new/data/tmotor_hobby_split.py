# -*- coding: utf-8 -*-
"""
把 T-MOTOR Hobby(cn.tmotorhobby.com 图片转录)数据 tmotor_motor_testdata.csv 拆分为
多旋翼 / 固定翼两份(只拆分，不合并进生产库)。

分类依据(T-MOTOR 产品线命名 + 图片产品名佐证)：
  F 系列  (F1204/F2004/F100/F50/F30 ...) = FPV/穿越机/航拍 多旋翼电机  → 多旋翼(活动候选)
  AT 系列 (AT8030/AT4120/AT2814 长轴 ...) = 85CC/长轴 固定翼电机       → 固定翼(存档)

产出：
  tmotor_hobby_multirotor_testdata.csv  = F 系列(多旋翼)
  tmotor_hobby_fixedwing_testdata.csv   = AT 系列(固定翼)
  原 tmotor_motor_testdata.csv 保持不动(全量存档)。
"""
import csv, os, io
from collections import OrderedDict

D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, 'tmotor_motor_testdata.csv')
MR_OUT = os.path.join(D, 'tmotor_hobby_multirotor_testdata.csv')
FW_OUT = os.path.join(D, 'tmotor_hobby_fixedwing_testdata.csv')

out = io.StringIO()
def w(*a): print(*a, file=out)

def family(model):
    """去 'T-MOTOR ' 前缀后取产品线：AT→固定翼, F→多旋翼。"""
    s = model.replace('T-MOTOR', '').strip()
    if s.upper().startswith('AT'):
        return 'AT'
    if s.upper().startswith('F'):
        return 'F'
    return '?'

with open(SRC, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); h = next(r); rows = list(r)
assert all(len(x) == 29 for x in rows), '存在非29列行，终止'

mr, fw, unknown = [], [], []
mr_m, fw_m = OrderedDict(), OrderedDict()
for row in rows:
    fam = family(row[0])
    if fam == 'F':
        mr.append(row); mr_m.setdefault(row[0], 0); mr_m[row[0]] += 1
    elif fam == 'AT':
        fw.append(row); fw_m.setdefault(row[0], 0); fw_m[row[0]] += 1
    else:
        unknown.append(row)

w('=== T-MOTOR Hobby 拆分 ===')
w(f'总行:{len(rows)} | 多旋翼F系列:{len(mr_m)}型号 {len(mr)}行 | 固定翼AT系列:{len(fw_m)}型号 {len(fw)}行 | 未分类:{len(unknown)}行')
assert not unknown, f'存在无法分类的型号: {sorted(set(x[0] for x in unknown))}'

# 扭矩完整度(图片转录，部分行可能缺扭矩)
def torque_ok(rs):
    return sum(1 for x in rs if x[23].strip() == 'original')   # 扭矩_补全来源
w(f'多旋翼扭矩original行: {torque_ok(mr)}/{len(mr)} | 固定翼: {torque_ok(fw)}/{len(fw)}')

def write_csv(path, rows_):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.writer(f); wr.writerow(h); wr.writerows(rows_)
write_csv(MR_OUT, mr)
write_csv(FW_OUT, fw)

w('')
w(f'--- 多旋翼 {os.path.basename(MR_OUT)} (F系列) ---')
for m, n in mr_m.items(): w(f'   {m}: {n}行')
w(f'--- 固定翼 {os.path.basename(FW_OUT)} (AT系列, 存档) ---')
for m, n in fw_m.items(): w(f'   {m}: {n}行')

open(os.path.join(D, 'tmotor_hobby_split_log.txt'), 'w', encoding='utf-8').write(out.getvalue())
print('OK 多旋翼:%d型号/%d行 固定翼:%d型号/%d行' % (len(mr_m), len(mr), len(fw_m), len(fw)))
