# -*- coding: utf-8 -*-
"""
把凯越(kaiyue)实测数据 kaiyue_motor_testdata.csv 构建为 MySQL
remodel_uavprop10k_test 表(17列)的行，生成 INSERT SQL 供 WAMP 导入，
使凯越电机可在 eval.html / design.html 的选型下拉中被选中并参与建模计算。

remodel 17 列构建方法(与 T-MOTOR 建模脚本口径一致，已用现有库逐值反推验证)：
  MotorBrand   = 'KAIYUE'               (与现有库拉丁品牌命名一致，规避 gbk 中文入库风险)
  MotorModel   = 型号去 'KY ' 前缀       (保留 HM/EX/ML/LE/FP/MR 产品线后缀以区分变体)
  PropModel    = 桨名(原样)
  VoltageV     = round(满油门行电压 / 4)  (S 数；凯越无官方额定电压，按测试台电压回退)
  PropDiaInch  = CSV 桨直径，缺则从桨名解析
  MotorKV      = KV
  MaxThrustKg  = max(拉力)               (克，列名虽 Kg 实为克，PHP 侧 /1000)
  MaxThrustEff = max(力效 g/W)
  MassMotPropESC = (电机重 + 桨重估 + 电调重估)/1000  (kg)
  MotorTemp    = 满油门行电机温度(凯越多为空)
  tKgiAp2/1/0  = 电流关于拉力(kg)的二次最小二乘拟合系数
  MaxCurrent   = 规格最大电流(A)，无则观测峰值
  RecESC       = 按最大电流匹配的通用电调档(凯越无官方电调型号，给通用建议)
  truCoef      = 0.96 (常量)
  MaxSpeed     = KV × S × 4  (理论空载转速；保证 PHP 侧 kn>0 恒成立)

⚠ 数据修正/近似：
  - 大电机重量单位错误修正：抓取时部分 ML/大功率电机的 kg 被误写为 g
    (如 C17680 '10.38g'、C235100 '22.6g')，凡重量数值 <100 一律 ×1000 还原为克，并打印清单。
  - 桨重/电调重按经验公式估算(与 EnduranceEval.php 的 ee_estimate_* 同口径)，
    仅影响 MassMotPropESC(载重能力估算)，不影响拉力曲线(曲线走 CSV 实测点)。
"""
import csv, os, re, io, math
from collections import defaultdict, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'kaiyue_multirotor_testdata.csv')   # 仅多旋翼(活动源)
OUT_SQL = os.path.join(HERE, '..', '..', '数据库文件', '导入', 'kaiyue_remodel.sql')
OUT_LOG = os.path.join(HERE, 'kaiyue_remodel_log.txt')

BRAND = 'KAIYUE'
COLS = ['MotorBrand','MotorModel','PropModel','VoltageV','PropDiaInch','MotorKV','MaxThrustKg',
        'MaxThrustEff','MassMotPropESC','MotorTemp','tKgiAp2','tKgiAp1','tKgiAp0','MaxCurrent',
        'RecESC','truCoef','MaxSpeed']

# 通用电调档(A)：按最大电流选“≥电流的最小档”，仅用于 RecESC 显示
ESC_BRACKETS = [30,40,50,60,80,100,120,150,200,250,300,350,400,500]

num_re = re.compile(r'(\d+(?:\.\d+)?)')
prop_re = re.compile(r'(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)')


def num(s):
    m = num_re.search(str(s));  return float(m.group(1)) if m else None


def polyfit2(xs, ys):
    """二次最小二乘 y=a2 x^2+a1 x+a0，返回(a2,a1,a0)。手写正规方程,免numpy。"""
    n = len(xs)
    if n < 3:   # 点太少无法二次拟合，退化为过原点线性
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


def choose_S(volts):
    """选取覆盖最多测试行的整数 S(电池格数)。
    必须匹配 EnduranceEval.php::ee_load_uavprop_points 的电压过滤：
    仅当 |测试电压/4 - S| <= 0.75 时该行才被采用为拉力曲线点。
    因此取使命中行数最多的 S(并列时取最接近 电压/4 均值者)，
    既保证 source=uavprop_csv、曲线覆盖最全，db_voltage=S*4 也贴合实测电压。"""
    vq = [v / 4.0 for v in volts if v]
    if not vq:
        return 0
    lo = max(1, int(math.floor(min(vq))) - 1)
    hi = int(math.ceil(max(vq))) + 1
    mean = sum(vq) / len(vq)
    best = None
    for S in range(lo, hi + 1):
        cov = sum(1 for x in vq if abs(x - S) <= 0.75)
        key = (cov, -abs(S - mean))
        if best is None or key > best[0]:
            best = (key, S)
    return best[1]


def rec_esc(maxc):
    for a in ESC_BRACKETS:
        if a >= maxc: return f'通用电调 {a}A'
    return f'通用电调 {ESC_BRACKETS[-1]}A+'


def est_prop_weight_g(dia, blades=2):
    """与 EnduranceEval.php ee_estimate_prop_weight 同口径(返回克)。"""
    if not dia or dia <= 0: return 0.0
    bf = 0.15 + max(2, blades) * 0.425
    if dia >= 25:
        return (0.433*dia*dia + 9.4) * bf
    return 0.09 * (dia**2.5) * bf


def est_esc_weight_g(S, maxc):
    """与 ee_estimate_esc_weight 同口径(返回克，未做占比夹逼)。"""
    if S <= 0 or maxc <= 0: return 0.0
    ve_max = S * 4.2
    return ve_max * maxc * 0.02376 + 16.04


def build_row(model, prop, rows, weight_fix_log):
    thr = [num(r['拉力 (g)']) or 0 for r in rows]
    cur = [num(r['电流 (A)']) or 0 for r in rows]
    volt = [num(r['电压']) or 0 for r in rows]
    eff = [num(r['力效 (g/W)']) or 0 for r in rows]
    imax = thr.index(max(thr))
    max_thrust = max(thr); max_eff = max(eff)
    kv = num(rows[0]['电机KV_解析']) or 0
    # S 数：取使 CSV 拉力曲线点命中最多的整数格数(见 choose_S)，以适配 PHP 端 |电压/4-S|<=0.75 过滤。
    S = choose_S(volt)
    # 电机重量：修正 kg 误写为 g(数值<100 视为 kg)
    mw = num(rows[0]['重量']) or 0
    if 0 < mw < 100:
        weight_fix_log.append((model, mw, mw*1000))
        mw *= 1000
    # 桨直径
    dia = num(rows[0]['螺旋桨直径_in'])
    if not dia:
        m = prop_re.search(prop)
        dia = float(m.group(1)) if m else None
    blades = int(num(rows[0]['桨叶数_估计']) or 2)
    spec_maxc = num(rows[0]['最大电流'])
    maxc = spec_maxc if spec_maxc else (max(cur) if cur else 0)
    prop_g = est_prop_weight_g(dia or 0, blades)
    esc_g = est_esc_weight_g(S, maxc)
    mass = (mw + prop_g + esc_g) / 1000.0
    a2,a1,a0 = polyfit2([t/1000.0 for t in thr], cur)
    temp = (rows[imax].get('电机温度 ') or '').strip()
    max_speed = kv * S * 4.0
    # 推荐电调：优先用桨名里并入的官方实测电调(如 "...(SE14100D)")，缺则按电流匹配通用档
    m_esc = re.search(r'\(([^()]+)\)\s*$', prop)
    rec = m_esc.group(1).strip() if m_esc else rec_esc(maxc)
    return {
        'MotorBrand': BRAND, 'MotorModel': model, 'PropModel': prop,
        'VoltageV': str(S), 'PropDiaInch': (f'{dia:g}' if dia else ''),
        'MotorKV': (f'{kv:g}' if kv else ''), 'MaxThrustKg': f'{max_thrust:g}',
        'MaxThrustEff': f'{max_eff:g}', 'MassMotPropESC': f'{mass:g}', 'MotorTemp': temp,
        'tKgiAp2': f'{a2:.5g}', 'tKgiAp1': f'{a1:.5g}', 'tKgiAp0': f'{a0:.5g}',
        'MaxCurrent': f'{maxc:g}', 'RecESC': rec, 'truCoef': '0.96',
        'MaxSpeed': f'{max_speed:g}',
    }


def strip_ky(model):
    return re.sub(r'^\s*KY\s+', '', model).strip()


def main():
    log = io.StringIO()
    def w(*a): print(*a, file=log)

    data = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    groups = OrderedDict()
    for r in data:
        groups.setdefault((strip_ky(r['型号']), r['螺旋桨']), []).append(r)

    sql = ['-- 凯越(KAIYUE)电机 remodel_uavprop10k_test 行 (供WAMP导入,eval/design页选型)',
           '-- 由 kaiyue_remodel_build.py 生成；品牌用拉丁 KAIYUE，型号去 KY 前缀',
           'USE bdm258386620_db;',
           "DELETE FROM `remodel_uavprop10k_test` WHERE `MotorBrand`='KAIYUE';  -- 幂等：先清旧凯越行再插入"]
    weight_fix_log = []
    built = []
    skipped = []
    for (model, prop), rows in groups.items():
        if not (num(rows[0]['电机KV_解析']) and num(rows[0]['拉力 (g)']) is not None):
            skipped.append((model, prop, 'KV或拉力缺失')); continue
        rr = build_row(model, prop, rows, weight_fix_log)
        if not rr['VoltageV'] or rr['VoltageV'] == '0':
            skipped.append((model, prop, '电压/ S 无法确定')); continue
        built.append(rr)
        vals = ", ".join("'" + str(rr[c]).replace("'", "''") + "'" for c in COLS)
        sql.append(f"INSERT INTO `remodel_uavprop10k_test` VALUES ({vals});")

    open(OUT_SQL, 'w', encoding='utf-8').write('\n'.join(sql) + '\n')

    # ---- 日志 ----
    w(f'=== 凯越 remodel 构建汇总 ===')
    w(f'输入行数: {len(data)} | (型号,桨)组合: {len(groups)} | 生成remodel行: {len(built)} | 跳过: {len(skipped)}')
    w(f'品牌: {BRAND} | 输出SQL: {OUT_SQL}')
    w('')
    w(f'--- 重量单位修正(kg误写为g, 已×1000): {len(weight_fix_log)}项 ---')
    seen = set()
    for m, old, new in weight_fix_log:
        if m in seen: continue
        seen.add(m); w(f'   {m}: {old:g}g -> {new:g}g')
    if skipped:
        w('--- 跳过 ---')
        for m,p,why in skipped: w(f'   {m} | {p} : {why}')
    w('')
    # 抽样合理性校验：MaxSpeed==KV*S*4；拟合在观测点残差
    w('--- 抽样(前25行)预览：型号|桨|S|KV|最大拉力g|力效|质量kg|电流A|MaxSpeed|电调 ---')
    for rr in built[:25]:
        w(f"   {rr['MotorModel']} | {rr['PropModel']} | {rr['VoltageV']}S | KV{rr['MotorKV']} | "
          f"{rr['MaxThrustKg']}g | {rr['MaxThrustEff']} | {rr['MassMotPropESC']}kg | "
          f"{rr['MaxCurrent']}A | n={rr['MaxSpeed']} | {rr['RecESC']}")
    # S 分布(便于发现高压ML系列的大S)
    from collections import Counter
    sc = Counter(int(rr['VoltageV']) for rr in built)
    w('')
    w('--- VoltageV(S) 分布 ---')
    w('   ' + ', '.join(f'{s}S×{n}' for s,n in sorted(sc.items())))

    open(OUT_LOG, 'w', encoding='utf-8').write(log.getvalue())
    print(f'OK built={len(built)} skipped={len(skipped)} weight_fixed={len(set(m for m,_,_ in weight_fix_log))}')


if __name__ == '__main__':
    main()
