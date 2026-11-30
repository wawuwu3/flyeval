# -*- coding: utf-8 -*-
"""
把 T-MOTOR Hobby 多旋翼(F系列) tmotor_hobby_multirotor_testdata.csv 追加进生产库
UAVProp-10K.imputed_backup_clean.csv，为 eval/design 页提供真实油门-拉力曲线点。

安全：备份、表头/列数校验、型号碰撞检查、只追加、核对。不做重量修正(微型电机重量本就<100g,真实)。
"""
import csv, os, shutil, re, io

D = os.path.dirname(os.path.abspath(__file__))
PROD = os.path.join(D, 'UAVProp-10K.imputed_backup_clean.csv')
SRC = os.path.join(D, 'tmotor_hobby_multirotor_testdata.csv')
PROD_BAK = PROD + '.backup_beforehobby_20260713'

out = io.StringIO()
def w(*a): print(*a, file=out)

def norm(m):
    s = m.lower()
    for ch in [' ','-','_','/','\\','*','x','×']: s = s.replace(ch,'')
    return s

with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); ph = next(r); prod_rows = list(r)
with open(SRC, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); sh = next(r); src_rows = list(r)

assert ph == sh, '表头不一致，终止'
assert all(len(x) == 29 for x in src_rows), '存在非29列行，终止'
w('表头一致:True | 生产库:', len(prod_rows), '| Hobby多旋翼:', len(src_rows))

# 碰撞检查：Hobby型号(去前缀)不应已在库
prod_norm = set(norm(x[0]) for x in prod_rows)
src_models = sorted(set(x[0] for x in src_rows))
collide = []
for m in src_models:
    nm = norm(m)
    if any(nm == pm or (nm in pm and len(nm) > 6) or (pm in nm and len(pm) > 6) for pm in prod_norm):
        collide.append(m)
w('Hobby型号:', src_models)
w('与库碰撞(应空):', collide)
assert not collide, f'检测到碰撞 {collide}，终止'

shutil.copy2(PROD, PROD_BAK)
w('生产库已备份 ->', os.path.basename(PROD_BAK))
with open(PROD, 'a', encoding='utf-8', newline='') as f:
    csv.writer(f).writerows(src_rows)

with open(PROD, encoding='utf-8-sig', newline='') as f:
    r = csv.reader(f); h2 = next(r); rows2 = list(r)
w('合并后表头一致:', h2 == ph)
w('合并后总行数:', len(rows2), '(应为', len(prod_rows)+len(src_rows), ')')
w('全部29列:', all(len(x)==29 for x in rows2))
w('BOM仍在:', open(PROD,'rb').read(3)==b'\xef\xbb\xbf')
added = [x for x in rows2 if x[0].startswith('T-MOTOR F')]
w('库中 T-MOTOR F 开头行(含新增):', len(added))
bad=0
for x in rows2:
    if x[0] in src_models:
        for i in [1,7,9,11]:  # 电压/电流/转速/拉力
            v=x[i].strip()
            if v:
                try: float(v)
                except: bad+=1
w('新增行数值非法数:', bad)

open(os.path.join(D,'tmotor_hobby_merge_log.txt'),'w',encoding='utf-8').write(out.getvalue())
print('OK prod_after=%d added=%d bad=%d' % (len(rows2), len(src_rows), bad))
