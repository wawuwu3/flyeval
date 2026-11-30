# -*- coding: utf-8 -*-
"""
把新增的 store.tmotor.com 电机(tmotor_store_new_testdata.csv)构建为 MySQL
remodel_uavprop10k_test 表的行，生成 INSERT SQL 供 WAMP 导入，供设计页测试。

remodel 18 列构建方法(已用现有 MN4004 逐值反推验证)：
  MotorBrand   = 'T-MOTOR'
  MotorModel   = 型号(去 T-MOTOR 前缀)
  PropModel    = 'T-MOTOR ' + 桨名
  VoltageV     = 规格「工作额定电压」的 S 数(见 SPEC_S；U 系列缺则 round(电压/4))
  PropDiaInch  = 桨直径
  MotorKV      = KV
  MaxThrustKg  = max(拉力)  (克，列名虽 Kg 实为克，算法里 /1000)
  MaxThrustEff = max(力效)  (整条曲线峰值力效 g/W)
  MassMotPropESC = (电机重 + 桨重 + 电调重)/1000  (kg)
  MotorTemp    = 满油门那行的电机温度
  tKgiAp2/1/0  = 电流关于拉力(kg)的二次最小二乘拟合系数
  MaxCurrent   = 规格最大电流(A)，无则观测峰值
  RecESC       = ESC 表中 maxI ≥ MaxCurrent 的最小档(大电流用 Common max XXXA)
  truCoef      = 0.96 (常量)
  MaxSpeed     = KV × S × 4.0  (理论空载转速)

⚠ 假设/近似(影响 MassMotPropESC 与重量相关选型)：
  - 桨重 G36X11.5/NS45X17.5/G29X9.5/G30X10.5 官网无单品，用同尺寸VZ桨或邻近NS插值估算(见 PROP_W 注释)
  - RecESC 规则按"≥最大电流的最小档"复现
"""
import csv, os, re, io
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = os.path.join(HERE, 'tmotor_store_new_testdata.csv')
DB = os.path.join(HERE, 'UAVProp-10K.imputed_backup_clean.csv')
OUT_SQL = os.path.join(HERE, '..', '..', '数据库文件', '导入', 'tmotor_store_new_remodel.sql')

# 桨重(g)：exact=官网实测，est=估算(注明来源)
PROP_W = {
    'VZ40':        (205, 'exact: 官网 VZ40x16.1=205g'),
    'VZ40X16.1':   (205, 'exact: 官网 205g'),
    'VZ42X16.5':   (273, 'exact: 官网 273g'),
    'NS47X18':     (320, 'exact: 官网 320g'),
    'NS52X20':     (430, 'exact: 官网 430g'),
    'G29X9.5':     (85,  'est: 同尺寸 VZ29x9.5=85g'),
    'G30X10.5':    (98,  'est: 同尺寸 VZ30x10.5=98g'),
    'G36X11.5':    (140, 'est: G32x11=107g 按(36/32)^2 缩放'),
    'NS45X17.5':   (290, 'est: NS30=72/NS47=320 线性插值'),
}
# 规格 S 数(来自官网「工作额定电压」)，键=(型号含KV)
SPEC_S = {
    'MN1115 KV110':14, 'MN1115 KV130':12, 'MN1118 KV90':14, 'MN1118 KV108':12,
    'MN1123 KV53':24, 'MN1130 KV45':24, 'MN1130 KV53':24, 'MN1315 KV100':14,
    'MN1320 KV49':24, 'MN1325 KV47':24, 'MN1330 KV40':24,
    # U12 II KV60 规格页无「工作额定电压」，用 round(电压/4) 回退
}
# ESC 目录(maxI -> (型号, 重g))：大电流用 Common 系列(来自 esc 表)
ESC_CAT = [(15,'T-MOTOR FLAME 15A',10),(25,'T-MOTOR FLAME 25A',20),(40,'T-MOTOR FLAME 40A',26),
           (60,'T-MOTOR FLAME 60A',73),(80,'T-MOTOR FLAME 80A',104),
           (100,'Common max 100A',130),(120,'Common max 120A',155),(150,'Common max 150A',200),
           (200,'Common max 200A',260),(250,'Common max 250A',325),(300,'Common max 300A',380),(320,'Common max 320A',405)]

def num(s):
    m = re.search(r'(\d+(?:\.\d+)?)', str(s));  return float(m.group(1)) if m else None

def polyfit2(xs, ys):
    """二次最小二乘 y=a2 x^2+a1 x+a0，返回(a2,a1,a0)。手写正规方程,免numpy。"""
    n=len(xs)
    Sx=sum(xs); Sx2=sum(x*x for x in xs); Sx3=sum(x**3 for x in xs); Sx4=sum(x**4 for x in xs)
    Sy=sum(ys); Sxy=sum(x*y for x,y in zip(xs,ys)); Sx2y=sum(x*x*y for x,y in zip(xs,ys))
    # 解 3x3: [[Sx4,Sx3,Sx2],[Sx3,Sx2,Sx],[Sx2,Sx,n]] · [a2,a1,a0] = [Sx2y,Sxy,Sy]
    A=[[Sx4,Sx3,Sx2],[Sx3,Sx2,Sx],[Sx2,Sx,n]]; b=[Sx2y,Sxy,Sy]
    # 高斯消元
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
    for mi,name,wt in ESC_CAT:
        if mi>=maxc: return name,wt
    return ESC_CAT[-1][1], ESC_CAT[-1][2]

def build_row(model, prop, rows, S, prop_w_g):
    thr=[num(r['拉力 (g)']) for r in rows]
    cur=[num(r['电流 (A)']) for r in rows]
    volt=[num(r['电压']) for r in rows]
    rpm=[num(r['转速']) for r in rows]
    eff=[num(r['力效 (g/W)']) for r in rows]
    imax=thr.index(max(thr))
    max_thrust=max(thr); max_eff=max(eff)
    temp=rows[imax]['电机温度 '].strip() or ''
    kv=num(rows[0]['电机KV_解析'])
    motor_w=num(rows[0]['重量']) or 0
    spec_maxc=num(rows[0]['最大电流'])
    maxc = spec_maxc if spec_maxc else max(cur)
    esc_name,esc_w=rec_esc(maxc)
    a2,a1,a0=polyfit2([t/1000.0 for t in thr], cur)   # 电流 vs 拉力(kg)
    dia=num(rows[0]['螺旋桨直径_in']) or num(prop)   # VZ40 无X分隔,从桨名取直径
    mass=(motor_w+prop_w_g+esc_w)/1000.0
    max_speed=kv*S*4.0
    return {
        'MotorBrand':'T-MOTOR','MotorModel':model,'PropModel':'T-MOTOR '+prop,
        'VoltageV':S,'PropDiaInch':(f'{dia:g}' if dia else ''),'MotorKV':(f'{kv:g}' if kv else ''),
        'MaxThrustKg':f'{max_thrust:g}','MaxThrustEff':f'{max_eff:g}','MassMotPropESC':f'{mass:g}',
        'MotorTemp':temp,'tKgiAp2':f'{a2:.5g}','tKgiAp1':f'{a1:.5g}','tKgiAp0':f'{a0:.5g}',
        'MaxCurrent':f'{maxc:g}','RecESC':esc_name,'truCoef':'0.96','MaxSpeed':f'{max_speed:g}',
    }

COLS=['MotorBrand','MotorModel','PropModel','VoltageV','PropDiaInch','MotorKV','MaxThrustKg',
      'MaxThrustEff','MassMotPropESC','MotorTemp','tKgiAp2','tKgiAp1','tKgiAp0','MaxCurrent',
      'RecESC','truCoef','MaxSpeed']

# ---------------- 自检：用现有 MN4004 KV300 复现(除MassMotPropESC外的列) ----------------
def self_test():
    rows=[r for r in csv.DictReader(open(DB,encoding='utf-8-sig')) if 'MN4004 KV300' in r['型号']]
    g=defaultdict(list)
    for r in rows: g[r['螺旋桨']].append(r)
    log=['=== 自检 MN4004 KV300 (对照现有remodel已知值) ===']
    # 已知 remodel: 13X4.4CF -> MaxThrustKg895 MaxSpeed7200 MaxCurrent9 tKgiAp(1.9428,3.328,-0.3291) 温度30 力效14.4
    rr=build_row('MN4004 KV300','13X4.4CF',g['T-MOTOR 13X4.4CF'],6,50)
    log.append(f"  13X4.4CF: MaxThrustKg={rr['MaxThrustKg']}(应895) MaxSpeed={rr['MaxSpeed']}(应7200) "
               f"MaxCurrent={rr['MaxCurrent']}(应9) 温度={rr['MotorTemp']}(应30) 力效={rr['MaxThrustEff']}(应14.4)")
    log.append(f"    tKgiAp2/1/0={rr['tKgiAp2']}/{rr['tKgiAp1']}/{rr['tKgiAp0']} (应≈1.9428/3.328/-0.3291)")
    return '\n'.join(log)

# ---------------- 构建新电机 remodel 行 ----------------
def main():
    log=io.StringIO()
    def w(*a): print(*a,file=log)
    w(self_test()); w('')
    data=list(csv.DictReader(open(NEW,encoding='utf-8-sig')))
    groups=defaultdict(list)
    for r in data:
        model=r['型号'].replace('T-MOTOR ','')
        groups[(model, r['螺旋桨'])].append(r)

    sql=['-- 新增 store.tmotor.com 电机的 remodel_uavprop10k_test 行 (供WAMP导入,设计页测试)',
         '-- 由 tmotor_store_remodel_build.py 生成；MassMotPropESC 中4个估算桨重见脚本注释',
         'USE bdm258386620_db;  -- 若库名不同请自行修改']
    rows_built=[]; skipped=[]
    for (model, prop), rows in sorted(groups.items()):
        if not (num(rows[0]['重量']) and num(rows[0]['重量'])>0):
            skipped.append((model, prop, '电机自重缺失(U系列规格未解析)'))   # 自动排除U12
            continue
        S=SPEC_S.get(model)
        if S is None:
            volts=[num(r['电压']) for r in rows if num(r['电压'])]
            S=round(max(volts)/4.0)   # U12 回退
        pw=PROP_W.get(prop)
        if pw is None:  # 兜底:未知桨按尺寸估
            pw=(150,'est: 未匹配, 粗估')
        rr=build_row(model, prop, rows, S, pw[0])
        rows_built.append((rr, pw[1]))
        vals=", ".join("'"+str(rr[c]).replace("'","''")+"'" for c in COLS)
        sql.append(f"INSERT INTO `remodel_uavprop10k_test` VALUES ({vals});  -- 桨重{pw[0]}g {pw[1]}")

    open(OUT_SQL,'w',encoding='utf-8').write('\n'.join(sql)+'\n')
    w(f'生成 remodel 行数: {len(rows_built)} -> {OUT_SQL}')
    if skipped:
        w('跳过(数据不全,未生成):')
        for m,p,why in skipped: w(f'   - {m} | {p} : {why}')
    w('=== 逐行预览 ===')
    for rr,src in rows_built:
        w(f"  {rr['MotorModel']} | {rr['PropModel']} | {rr['VoltageV']}S | "
          f"最大拉力{rr['MaxThrustKg']}g 力效{rr['MaxThrustEff']} 质量{rr['MassMotPropESC']}kg "
          f"电流{rr['MaxCurrent']}A 电调[{rr['RecESC']}] 转速{rr['MaxSpeed']} | {src}")
    open(os.path.join(HERE,'tmotor_store_remodel_log.txt'),'w',encoding='utf-8').write(log.getvalue())
    print('OK rows=',len(rows_built))

if __name__=='__main__':
    main()
