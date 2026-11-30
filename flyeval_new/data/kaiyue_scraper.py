# -*- coding: utf-8 -*-
"""
凯越科技官网(kaiyuemotor.com)电机测试数据爬取 + 转换脚本
------------------------------------------------------------------
用途：
  抓取官网各电机系列的油门-拉力测试数据，转换为与
  UAVProp-10K.imputed_backup_clean.csv 完全一致的 29 列格式，
  输出到 kaiyue_motor_testdata.csv。

原理：
  官网是 Vite 打包的纯静态 SPA，产品与测试数据以 JSON 静态文件提供：
    - 产品总表:   /data/productsAlldata.json
    - 各系列测试: /data/{series}-testdata.json
  前端逻辑: fetch(`/data/${series}-testdata.json`) 后按 goodsId 匹配取 testdataList。

用法：
  python kaiyue_scraper.py            # 抓取并生成 CSV（默认输出到脚本同目录）
"""
import json, csv, re, os, sys, urllib.request

BASE = 'https://www.kaiyuemotor.com'
# 官网含真实测试数据的电机系列（其余系列该 JSON 不存在，会回退到首页）
SERIES = ['motor-vtol', 'motor-evtol', 'motor-fixed-wing', 'motor-multi-rotor']

# 目标 29 列表头（与现有数据库文件保持一致，注意「电机温度 」末尾有空格）
FIELDS = ['型号', '电压', '重量', '最大电流', '最大功率', '螺旋桨', '油门点',
          '电流 (A)', '功率 (W)', '转速', '扭矩 (N*m)', '拉力 (g)', '力效 (g/W)',
          '电机温度 ', '电阻（毫欧）', '油门点_原始数值', '油门点_统一0到1',
          '油门点_补全0到1', '油门点_补全来源', '转速_原始数值', '转速_统一rpm',
          '扭矩_原始_Nm', '扭矩_补全_Nm', '扭矩_补全来源', '螺旋桨直径_in',
          '螺距_in', '桨叶数_估计', '电机KV_解析', '特征缺失提示']

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'kaiyue_motor_testdata.csv')

prop_re = re.compile(r'(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)')
num_re = re.compile(r'(\d+(?:\.\d+)?)')


def fetch_json(path):
    """抓取官网 JSON；SPA 对不存在的文件会返回 index.html，此时抛错。"""
    url = BASE + path
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError(f'{path} 未返回 JSON（可能该系列无测试数据文件）')


def fmt_g(v):
    return f'{v:g}'


def parse_weight(s):
    """统一为克。官网大电机重量带 kg 单位(如 '10.38kg±0.1kg')，需 ×1000 换算，
    否则会被误当成 10.38g(修复此前 ML 大电机重量单位错误的根因)。"""
    m = num_re.search(s or '')
    if not m:
        return ''
    v = float(m.group(1))
    if re.search(r'k\s*g', s or '', re.I):   # KG -> 克
        v *= 1000
    return f'{v:g}g'


def parse_resistance(s):
    m = num_re.search(s or '')
    return f'{float(m.group(1))}' if m else ''


def parse_maxpower(s):
    """统一为 W：5KW->5000W，1000W->1000W"""
    m = num_re.search(s or '')
    if not m:
        return ''
    val = float(m.group(1))
    if re.search(r'k\s*w', s, re.I):
        val *= 1000
    return f'{int(round(val))}W'


def parse_kv(model, kv_value):
    if model:
        m = re.search(r'(\d+(?:\.\d+)?)\s*KV', model, re.I)
        if m:
            return f'{float(m.group(1))}'
    m = num_re.search(kv_value or '')
    return f'{float(m.group(1))}' if m else ''


def parse_prop(prop):
    """返回 (直径_in, 螺距_in, 桨叶数, 缺失提示)"""
    blades = '3' if ('三叶' in (prop or '') or '3叶' in (prop or '')) else '2'
    m = prop_re.search(prop or '')
    if m:
        return fmt_g(float(m.group(1))), fmt_g(float(m.group(2))), blades, ''
    return '', '', blades, 'prop_d|prop_p'


def main():
    print('抓取产品总表 /data/productsAlldata.json ...')
    prods = fetch_json('/data/productsAlldata.json')
    by_id = {p['goodsId']: p for p in prods}

    # 阶段1：跨系列收集所有测试组，按 (型号, 桨, 电调) 全局去重(保留测试点最多的一组)。
    # 官网同一「电机+桨」会用不同电调各测一组(如 C10012 的 SE14100D / 14S200A)，必须按电调区分，
    # 否则多条曲线会被混插成错误曲线；且同型号会同时出现在 vtol 与 evtol 系列，需全局去重避免重复行。
    collected = {}   # (model, prop, esc) -> (meta, run)
    order = []
    for series in SERIES:
        print(f'抓取测试数据 /data/{series}-testdata.json ...')
        try:
            data = fetch_json(f'/data/{series}-testdata.json')
        except RuntimeError as e:
            print(f'  跳过：{e}')
            continue

        for entry in data:
            gid = entry.get('goodsId')
            tl = entry.get('testdataList') or []
            if not tl:
                continue
            specs = by_id.get(gid, {}).get('specs', {})
            model = specs.get('model') or entry.get('tag') or gid
            # 最大电流 = 该电机所有测试点里的实测峰值电流(电机级)
            peak = 0.0
            for run in tl:
                for pt in run.get('testData', []):
                    try:
                        peak = max(peak, float(pt.get('current') or 0))
                    except (ValueError, TypeError):
                        pass
            meta = {
                'model': model,
                'weight': parse_weight(specs.get('weight')),
                'max_power': parse_maxpower(specs.get('maxPower')),
                'resistance': parse_resistance(specs.get('resistance')),
                'kv': parse_kv(model, specs.get('kvValue')),
                'max_current': f'{round(peak, 1):g}A' if peak > 0 else '',
            }
            for run in tl:
                ti = run.get('testInfo', {})
                key = (model, ti.get('propeller', ''), (ti.get('esc') or '').strip())
                npts = len(run.get('testData', []))
                if key not in collected:
                    collected[key] = (meta, run); order.append(key)
                elif npts > len(collected[key][1].get('testData', [])):
                    collected[key] = (meta, run)   # 保留更完整的一组

    # 阶段2：生成 29 列行。电调并入桨名以区分同电机同桨的不同电调测试。
    rows = []
    for key in order:
        meta, run = collected[key]
        model, prop, esc = key
        prop_label = f'{prop} ({esc})' if esc else prop   # 例: 31.2X10.2折叠桨 (SE14100D)
        ti = run.get('testInfo', {})
        unit = (ti.get('pullUnit') or 'gf').strip().lower()
        factor = 1000 if unit == 'kg' else 1  # kg/Kg -> 克
        pd, pp, blades, miss = parse_prop(prop)   # 直径/螺距从原始桨名解析(不含电调后缀)
        for pt in run.get('testData', []):
            try:
                thr = float(pt['throttle'])
            except (KeyError, ValueError):
                continue
            v = round(thr / 100.0, 4)
            thr_norm = str(v)
            elec = pt.get('elecPower', '')
            rpm = pt.get('rpm', '')
            torque = pt.get('torque', '')
            syseff = pt.get('sysEfficiency', '')
            try:
                pull_g = f'{round(float(pt.get("pull")) * factor, 3):g}'
            except (ValueError, TypeError):
                pull_g = ''
            if (not str(syseff).strip()) and pull_g and elec:
                try:
                    syseff = f'{round(float(pull_g) / float(elec), 2)}'
                except (ValueError, ZeroDivisionError):
                    syseff = ''
            rpm_f = f'{float(rpm)}' if str(rpm).strip() else ''

            rows.append({
                '型号': model, '电压': pt.get('voltage', ''), '重量': meta['weight'],
                '最大电流': meta['max_current'], '最大功率': meta['max_power'], '螺旋桨': prop_label,
                '油门点': fmt_g(v), '电流 (A)': pt.get('current', ''), '功率 (W)': elec,
                '转速': rpm, '扭矩 (N*m)': torque, '拉力 (g)': pull_g, '力效 (g/W)': syseff,
                '电机温度 ': '', '电阻（毫欧）': meta['resistance'],
                '油门点_原始数值': thr_norm, '油门点_统一0到1': thr_norm,
                '油门点_补全0到1': thr_norm, '油门点_补全来源': 'original_normalized',
                '转速_原始数值': rpm_f, '转速_统一rpm': rpm_f,
                '扭矩_原始_Nm': torque, '扭矩_补全_Nm': torque, '扭矩_补全来源': 'original',
                '螺旋桨直径_in': pd, '螺距_in': pp, '桨叶数_估计': blades,
                '电机KV_解析': meta['kv'], '特征缺失提示': miss,
            })

    n_products = len(set(k[0] for k in order))
    n_runs = len(order)

    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS)
        wr.writeheader()
        wr.writerows(rows)

    print(f'完成：产品 {n_products} 个，测试组 {n_runs} 组，数据 {len(rows)} 行')
    print(f'已写入：{OUT}')


if __name__ == '__main__':
    sys.exit(main())
