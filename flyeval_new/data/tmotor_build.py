# -*- coding: utf-8 -*-
"""
把逐张图片转录的 T-MOTOR 实测数据(tmotor_data.MOTORS) 生成为
与 UAVProp-10K.imputed_backup_clean.csv 一致的 29 列 CSV。
只收录「完整」的测试块；网页无扭矩列，故扭矩相关列留空并在特征缺失提示标注。
每行数据: [油门%, 拉力g, 电压V, 电流A, 转速rpm, 功率W, 力效g/W]
"""
import csv, os
from tmotor_data import MOTORS

EXISTING = r'g:\rflysim.com\flyeval_new\data\UAVProp-10K.imputed_backup_clean.csv'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tmotor_motor_testdata.csv')

with open(EXISTING, encoding='utf-8-sig', newline='') as f:
    FIELDS = next(csv.reader(f))

def num(x):
    """去掉多余 .0"""
    return f'{x:g}'

rows = []
for m in MOTORS:
    for b in m['blocks']:
        for r in b['rows']:
            thr, pull, volt, cur, rpm, power, eff = r[:7]
            torque = r[7] if len(r) > 7 else None      # 新版F50/F30表带扭矩，旧表无
            has_t = torque is not None
            v = round(thr/100.0, 4)
            rows.append({
                '型号': m['model'], '电压': num(volt), '重量': m['weight'],
                '最大电流': m['max_current'], '最大功率': m['max_power'],
                '螺旋桨': b['prop'], '油门点': num(v),
                '电流 (A)': num(cur), '功率 (W)': num(power), '转速': num(rpm),
                '扭矩 (N*m)': (num(torque) if has_t else ''),
                '拉力 (g)': num(pull), '力效 (g/W)': num(eff),
                '电机温度 ': b.get('temp', ''), '电阻（毫欧）': m['resistance'],
                '油门点_原始数值': str(v), '油门点_统一0到1': str(v), '油门点_补全0到1': str(v),
                '油门点_补全来源': 'original_normalized',
                '转速_原始数值': f'{float(rpm)}', '转速_统一rpm': f'{float(rpm)}',
                '扭矩_原始_Nm': (num(torque) if has_t else ''),
                '扭矩_补全_Nm': (num(torque) if has_t else ''),
                '扭矩_补全来源': ('original' if has_t else ''),
                '螺旋桨直径_in': b.get('diameter', ''), '螺距_in': b.get('pitch', ''),
                '桨叶数_估计': b.get('blades', ''),
                '电机KV_解析': (f"{float(m['kv'])}" if m.get('kv') not in ('', None) else ''),
                '特征缺失提示': ('' if has_t else 'torque'),
            })

with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=FIELDS)
    wr.writeheader(); wr.writerows(rows)

# 汇总
from collections import Counter
by_motor = Counter(m['model'] for m in MOTORS for b in m['blocks'] for _ in b['rows'])
print(f'电机数: {len(MOTORS)}  测试块: {sum(len(m["blocks"]) for m in MOTORS)}  数据行: {len(rows)}')
print('输出:', OUT)
