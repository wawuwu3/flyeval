# -*- coding: utf-8 -*-
"""
把 T-MOTOR Hobby 多旋翼(F系列) tmotor_hobby_multirotor_testdata.csv 构建为 MySQL
remodel_uavprop10k_test 行，供 eval/design 页选型。口径与凯越建模脚本一致。

差异点(相对凯越脚本)：
  - 品牌 T-MOTOR HOBBY，型号去 'T-MOTOR ' 前缀。
  - F30 6S/4S/3S 型号名自带电池格数：S 直接取型号里的「NS」(=6/4/3)，且恰等于 测试电压/4。
    其余 F 系列(按KV命名)用覆盖最优 S(见 choose_S)。
  - F30 缺 KV：定桨满油门 rpm/V 远低于空载、无法直接当 KV；用 KV≈满油门rpm/(S×4)/0.85
    (贴合实测最大转速的空载外推)，MaxSpeed=KV×S×4 随之一致。
    注：KV 只影响悬停油门%/转速等次要项；拉力曲线走 CSV 实测点，与 KV 无关。
  - 这批是微型 FPV 电机，重量本就 <100g(真实)，不做凯越那种 kg 误写修正。
  - Hobby 数据无电调字段，RecESC 按电流匹配通用档。
"""
import csv, os, re, io, math
from collections import defaultdict, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'tmotor_hobby_multirotor_testdata.csv')
OUT_SQL = os.path.join(HERE, '..', '..', '数据库文件', '导入', 'tmotor_hobby_remodel.sql')
OUT_MIGRATION_SQL = os.path.join(HERE, '..', '..', '数据库文件', '导入', 'tmotor_hobby_brand_migration.sql')
OUT_LOG = os.path.join(HERE, 'tmotor_hobby_remodel_log.txt')

LEGACY_BRAND = 'T-MOTOR'
BRAND = 'T-MOTOR HOBBY'
HOBBY_MODELS = (
    'F1204 KV6500',
    'F100 1100KV',
    'F2004 KV1700',
    'F50 2150KV',
    'F30 3S',
    'F30 4S',
    'F30 6S',
)
COLS = ['MotorBrand','MotorModel','PropModel','VoltageV','PropDiaInch','MotorKV','MaxThrustKg',
        'MaxThrustEff','MassMotPropESC','MotorTemp','tKgiAp2','tKgiAp1','tKgiAp0','MaxCurrent',
        'RecESC','truCoef','MaxSpeed']
ESC_BRACKETS = [10,15,20,25,30,40,50,60,80,100,120,150]
num_re = re.compile(r'(\d+(?:\.\d+)?)')
prop_re = re.compile(r'(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)')


def num(s):
    m = num_re.search(str(s)); return float(m.group(1)) if m else None


def choose_S(volts):
    """使 CSV 拉力曲线点命中最多的整数 S(见凯越脚本同名函数说明)。"""
    vq = [v / 4.0 for v in volts if v]
    if not vq: return 0
    lo = max(1, int(math.floor(min(vq))) - 1); hi = int(math.ceil(max(vq))) + 1
    mean = sum(vq) / len(vq); best = None
    for S in range(lo, hi + 1):
        cov = sum(1 for x in vq if abs(x - S) <= 0.75)
        key = (cov, -abs(S - mean))
        if best is None or key > best[0]: best = (key, S)
    return best[1]


def polyfit2(xs, ys):
    n = len(xs)
    if n < 3:
        k = (sum(x*y for x,y in zip(xs,ys)) / sum(x*x for x in xs)) if any(xs) else 0.0
        return (0.0, k, 0.0)
    Sx=sum(xs); Sx2=sum(x*x for x in xs); Sx3=sum(x**3 for x in xs); Sx4=sum(x**4 for x in xs)
    Sy=sum(ys); Sxy=sum(x*y for x,y in zip(xs,ys)); Sx2y=sum(x*x*y for x,y in zip(xs,ys))
    A=[[Sx4,Sx3,Sx2],[Sx3,Sx2,Sx],[Sx2,Sx,n]]; b=[Sx2y,Sxy,Sy]
    for i in range(3):
        p=A[i][i]
        if abs(p)<1e-12: return (0.0,0.0,0.0)
        for j in range(i,3): A[i][j]/=p
        b[i]/=p
        for k in range(3):
            if k!=i:
                f=A[k][i]
                for j in range(i,3): A[k][j]-=f*A[i][j]
                b[k]-=f*b[i]
    return (b[0],b[1],b[2])


def rec_esc(maxc):
    for a in ESC_BRACKETS:
        if a >= maxc: return f'通用电调 {a}A'
    return f'通用电调 {ESC_BRACKETS[-1]}A+'


def est_prop_weight_g(dia, blades=2):
    if not dia or dia <= 0: return 0.0
    bf = 0.15 + max(2, blades) * 0.425
    if dia >= 25: return (0.433*dia*dia + 9.4) * bf
    return 0.09 * (dia**2.5) * bf


def est_esc_weight_g(S, maxc):
    if S <= 0 or maxc <= 0: return 0.0
    return S * 4.2 * maxc * 0.02376 + 16.04


def strip_brand(model):
    return re.sub(r'^\s*T-?MOTOR\s+', '', model, flags=re.I).strip()


def build_row(model, prop, rows, kv_note):
    thr=[num(r['拉力 (g)']) or 0 for r in rows]
    cur=[num(r['电流 (A)']) or 0 for r in rows]
    volt=[num(r['电压']) or 0 for r in rows]
    rpm=[num(r['转速']) or 0 for r in rows]
    eff=[num(r['力效 (g/W)']) or 0 for r in rows]
    imax=thr.index(max(thr))
    max_thrust=max(thr); max_eff=max(eff)
    # S：型号名含「NS」则直接取，否则覆盖最优
    m_s = re.search(r'\b(\d+)S\b', model)
    S = int(m_s.group(1)) if m_s else choose_S(volt)
    # KV：有则用，缺则由满油门转速外推(F30)
    kv = num(rows[0]['电机KV_解析'])
    if not kv:
        rpm_ft = rpm[imax];
        if rpm_ft and S:
            kv = round(rpm_ft / (S*4) / 0.85)
            kv_note.append((model, f'KV由满油门转速{rpm_ft:g}外推≈{kv:g}'))
        else:
            kv = 0
    mw = num(rows[0]['重量']) or 0   # 微型电机真实重量,不做<100修正
    dia = num(rows[0]['螺旋桨直径_in'])
    if not dia:
        m = prop_re.search(prop); dia = float(m.group(1)) if m else None
    blades = int(num(rows[0]['桨叶数_估计']) or 2)
    spec_maxc = num(rows[0]['最大电流'])
    maxc = spec_maxc if spec_maxc else (max(cur) if cur else 0)
    prop_g = est_prop_weight_g(dia or 0, blades)
    esc_g = est_esc_weight_g(S, maxc)
    mass = (mw + prop_g + esc_g) / 1000.0
    a2,a1,a0 = polyfit2([t/1000.0 for t in thr], cur)
    temp = (rows[imax].get('电机温度 ') or '').strip()
    max_speed = (kv or 0) * S * 4.0
    return {
        'MotorBrand': BRAND, 'MotorModel': model, 'PropModel': prop,
        'VoltageV': str(S), 'PropDiaInch': (f'{dia:g}' if dia else ''),
        'MotorKV': (f'{kv:g}' if kv else ''), 'MaxThrustKg': f'{max_thrust:g}',
        'MaxThrustEff': f'{max_eff:g}', 'MassMotPropESC': f'{mass:g}', 'MotorTemp': temp,
        'tKgiAp2': f'{a2:.5g}', 'tKgiAp1': f'{a1:.5g}', 'tKgiAp0': f'{a0:.5g}',
        'MaxCurrent': f'{maxc:g}', 'RecESC': rec_esc(maxc), 'truCoef': '0.96',
        'MaxSpeed': f'{max_speed:g}',
    }


def main():
    log = io.StringIO()
    def w(*a): print(*a, file=log)
    data = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    groups = OrderedDict()
    for r in data:
        groups.setdefault((strip_brand(r['型号']), r['螺旋桨']), []).append(r)

    delete_brands = ', '.join("'%s'" % value for value in (LEGACY_BRAND, BRAND))
    delete_models = ', '.join("'%s'" % value for value in HOBBY_MODELS)
    sql = ['-- T-MOTOR Hobby(F系列多旋翼) remodel_uavprop10k_test 行 (供WAMP导入)',
           '-- 由 tmotor_hobby_remodel_build.py 生成；品牌 T-MOTOR HOBBY，型号去前缀',
           'USE bdm258386620_db;',
           "DELETE FROM `remodel_uavprop10k_test` "
           "WHERE `MotorBrand` IN (%s) AND `MotorModel` IN (%s);  -- 幂等：清理拆分前后Hobby行"
           % (delete_brands, delete_models)]
    built = []; kv_note = []
    for (model, prop), rows in groups.items():
        rr = build_row(model, prop, rows, kv_note)
        built.append(rr)
        vals = ", ".join("'" + str(rr[c]).replace("'", "''") + "'" for c in COLS)
        sql.append(f"INSERT INTO `remodel_uavprop10k_test` VALUES ({vals});")
    actual_models = {rr['MotorModel'] for rr in built}
    assert actual_models == set(HOBBY_MODELS), (
        'Hobby型号集合发生变化，终止生成: expected=%s actual=%s'
        % (sorted(HOBBY_MODELS), sorted(actual_models))
    )
    open(OUT_SQL, 'w', encoding='utf-8').write('\n'.join(sql) + '\n')
    migration_sql = [
        '-- T-MOTOR Hobby 品牌拆分：仅迁移已确认的 7 个型号，可重复执行',
        'USE bdm258386620_db;',
        "UPDATE `remodel_uavprop10k_test` SET `MotorBrand`='%s' "
        "WHERE `MotorBrand`='%s' AND `MotorModel` IN (%s);"
        % (BRAND, LEGACY_BRAND, delete_models),
        "SELECT `MotorBrand`, `MotorModel`, COUNT(*) AS `RowCount` "
        "FROM `remodel_uavprop10k_test` WHERE `MotorBrand` IN (%s) "
        "AND `MotorModel` IN (%s) GROUP BY `MotorBrand`, `MotorModel` "
        "ORDER BY `MotorBrand`, `MotorModel`;"
        % (delete_brands, delete_models),
    ]
    open(OUT_MIGRATION_SQL, 'w', encoding='utf-8').write('\n'.join(migration_sql) + '\n')

    w('=== T-MOTOR Hobby(多旋翼) remodel 构建 ===')
    w(f'输入行:{len(data)} | (型号,桨)组:{len(groups)} | remodel行:{len(built)}')
    w('--- KV 外推(F30) ---')
    seen=set()
    for m,note in kv_note:
        if m in seen: continue
        seen.add(m); w(f'   {m}: {note}')
    w('--- 逐行预览 ---')
    for rr in built:
        w(f"   {rr['MotorModel']} | {rr['PropModel']} | {rr['VoltageV']}S | KV{rr['MotorKV']} | "
          f"最大拉力{rr['MaxThrustKg']}g 力效{rr['MaxThrustEff']} 质量{rr['MassMotPropESC']}kg "
          f"电流{rr['MaxCurrent']}A n={rr['MaxSpeed']} {rr['RecESC']}")
    open(OUT_LOG, 'w', encoding='utf-8').write(log.getvalue())
    print('OK built=%d' % len(built))


if __name__ == '__main__':
    main()
