"""Build a read-only, whitelisted snapshot for the Windows database viewer."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EXPORTS = ROOT / 'output/数据库文件'
DATABASE = EXPORTS / 'Selection_Database_All_20261110.csv'
WORK_POINTS = EXPORTS / 'UAVProp-10K_Excel_UTF8_BOM_20261106.csv'
CATALOG = ROOT / 'rflysim.com/artifacts/requirements-to-configuration-20261116/catalog_start.json'
PREDICTIONS = ROOT / 'rflysim.com/data/selection-catalog-price-predictions.json'


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def number(value):
    try:
        result = float(value)
        if float('-inf') < result < float('inf'):
            return result
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def price(value):
    result = number(value)
    return round(result, 2) if result and result > 0 else None


def normalized(brand, model):
    return (brand or '').strip().lower(), (model or '').replace('*', '').strip().lower()


def battery_key(row):
    return (*normalized(row['brand'], row['type']),
            *(number(row[k]) for k in ('capacity', 'weight', 'Ccon', 'totalV')),
            row['cellType'].strip().lower())


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def column(title, numeric=False):
    return {'title': title, 'numeric': numeric}


def headings(names, numeric=()):
    return [column(name, name in numeric) for name in names]


def table(key, title, subtitle, fields, rows, numeric=(), visible=None, status=-1):
    return dict(key=key, title=title, subtitle=subtitle, columns=headings(fields, numeric),
                rows=rows, visible=visible or len(fields), status=status)


def component_tables(raw):
    motor_predictions = {r['motor_num']: r for r in raw['motor_price_prediction']}
    battery_predictions = {battery_key(r): r for r in raw['battery_price_prediction']}
    layouts = {
        'motor': ('电机目录', [('KV', '电机 KV'), ('weight', '质量 (g)'), ('Immax', '最大电流（原表）')]),
        'propeller': ('螺旋桨目录', [('diameter', '桨径 (in)'), ('pitch', '螺距 (in)'), ('number', '叶片数')]),
        'esc': ('电调目录', [('maxI', '最大电流 (A)'), ('weight', '质量 (g)'), ('maxVoS', '最大串数 (S)')]),
        'battery': ('电池目录', [('capacity', '容量 (mAh)'), ('Snum', '串数 (S)'), ('cellType', '电池体系')]),
    }
    for key, (title, specs) in layouts.items():
        rows = []
        for r in raw[key]:
            prediction = {}
            if key == 'motor':
                prediction = motor_predictions.get(r['num'], {})
            if key == 'battery':
                prediction = battery_predictions.get(battery_key(r), {})
            observed = price(r.get('price_cny') if key == 'motor' else r.get('price'))
            predicted = price(r.get('predicted_price_cny') or prediction.get('predicted_price_cny'))
            state = '观测价' if observed is not None else '预测价' if predicted is not None else '暂无价格'
            rows.append([
                r['brand'], r['type'], *[r[name] if name == 'cellType' else number(r[name]) for name, _ in specs],
                observed or predicted, state,
                r.get('price_source_name') or ('目录价格' if observed is not None else
                    r.get('price_prediction_method') or prediction.get('model_name') or ''),
                r.get('price_source_url') or (r.get('price_prediction_source_url') if state == '预测价' else '') or '',
                (r.get('price_checked_at') or '') if state == '观测价' else
                    prediction.get('generated_at') or prediction.get('model_generated_at') or '',
                r.get('price_match_status', ''),
                price(prediction.get('reference_lower_cny')) if state == '预测价' else None,
                price(prediction.get('reference_upper_cny')) if state == '预测价' else None,
                prediction.get('risk_level', '') if state == '预测价' else '',
                r.get('num') or r['source_row'],
            ])
        labels = [caption for _, caption in specs]
        fields = ['品牌', '型号', *labels, '价格 (元)', '价格类型', '价格来源或模型', '来源链接', '核对或生成时间',
                  '报价匹配状态', '预测参考下限 (元)', '预测参考上限 (元)', '预测风险', '源记录编号']
        numeric = [caption for name, caption in specs if name != 'cellType']
        yield table(key, title, '数据库导出 · 2026-11-10', fields, rows,
                    [*numeric, fields[5], fields[11], fields[12]], visible=7, status=6)


def catalog_table(data, predictions):
    observations = {normalized(r['brand'], r['model']): r for r in data['motor_prices']}
    manual = {normalized(r['brand'], r['model']): r for r in data['manual_prices']}
    estimate = {normalized(r['brand'], r['model']): r for r in predictions['predictions']}
    rows = []
    for r in data['rows']:
        key = normalized(r['MotorBrand'], r['MotorModel'])
        observation = observations.get(key, {})
        delisted = str(observation.get('delisted')) == '1'
        observed = price(manual.get(key, {}).get('price_cny')) or price(observation.get('price_cny'))
        predicted = price(estimate.get(key, {}).get('unit_price_cny'))
        value = None if delisted else observed or predicted
        status = ('已下架' if delisted else '观测价' if observed else '预测价' if predicted else '暂无价格')
        rows.append([r['MotorBrand'], r['MotorModel'], r['PropModel'], number(r['VoltageV']),
                     number(r['MaxThrustKg']), number(r['MaxCurrent']), number(r['MaxThrustEff']), value, status,
                     r['RecESC'], number(r['MotorKV']), number(r['PropDiaInch']), number(r['MaxSpeed']),
                     number(r['MassMotPropESC']), number(r['tKgiAp2']), number(r['tKgiAp1']), number(r['tKgiAp0'])])
    labels = ['品牌', '电机型号', '螺旋桨', '串数 (S)', '最大拉力 (g)', '最大电流 (A)', '最大拉力点力效 (g/W)',
              '单电机价 (元)', '价格类型', '关联电调', '电机 KV', '桨径 (in)', '最大转速 (rpm)',
              '单组动力质量 (kg)', '电流拟合二次项', '电流拟合一次项', '电流拟合常数项']
    return table('catalog', '动力组合', 'FlyEval 冻结选型快照 · 2026-11-16', labels, rows,
                 [*labels[3:8], *labels[10:]], visible=9, status=8)


def work_points():
    groups = defaultdict(list)
    for r in read_csv(WORK_POINTS):
        identity = tuple(r[k] for k in ('型号', '螺旋桨', '电压扫描组', '扫描参考电压(V)'))
        keys = ('电压', '油门点_统一0到1', '油门点_补全0到1', '电流 (A)', '功率 (W)',
                '转速_统一rpm', '拉力 (g)', '力效 (g/W)', '扭矩_原始_Nm', '扭矩_补全_Nm')
        groups[identity].append([*[number(r[k]) for k in keys], r['油门点_补全来源'], r['扭矩_补全来源']])
    series, rows = [], []
    for (motor, prop, group, reference), points in groups.items():
        measured = [p[6] for p in points if p[6] is not None]
        rows.append([motor.split()[0] if motor.split() else '', motor, prop, group, number(reference), len(points),
                     max(measured) if measured else None, len(series)])
        series.append(points)
    labels = ['品牌', '电机型号', '螺旋桨', '扫描组', '参考电压 (V)', '工作点数', '最大记录拉力 (g)']
    return table('curves', '性能曲线', 'UAVProp-10K 清洗工作点导出 · 2026-11-06', labels, rows, labels[4:]), series


def build():
    allowed = {'motor', 'propeller', 'esc', 'battery', 'motor_price_prediction',
               'battery_price_prediction', 'motor_price_observation', 'selection_component_price'}
    raw = defaultdict(list)
    for row in read_csv(DATABASE):
        name = row.get('source_table')
        if name in allowed:
            prefix = name + '.'
            record = {k[len(prefix):]: v for k, v in row.items() if k and k.startswith(prefix)}
            record['source_row'] = row['source_row']
            raw[name].append(record)
    curves, points = work_points()
    database = read_json(CATALOG)
    tables = [catalog_table(database, read_json(PREDICTIONS)), curves, *component_tables(raw)]
    observations = [[r['brand'], r['model'], price(r['price_cny']), number(r['amount']), r['currency'], r['source_name'],
                     r['checked_at'], r['match_method'], r['source_url'], r['motor_num']]
                    for r in raw['motor_price_observation']]
    tables.append(table('quotes', '电机报价记录', '数据库导出 · 2026-11-10',
                        ['品牌', '型号', '折算价 (元)', '原币金额', '币种', '来源', '核对时间', '匹配方法', '来源链接', '电机 ID'],
                        observations, ['折算价 (元)', '原币金额'], visible=7))
    components = [[r['component_kind'], r['model_key'], price(r['unit_price_cny']),
                   {'observed': '观测价', 'predicted': '预测价'}.get(r['price_kind'], r['price_kind']),
                   r['method'], r['checked_at'], r['source_url']] for r in raw['selection_component_price']]
    tables.append(table('mapped', '选型部件价格', 'FlyEval 电调与桨价格映射 · 2026-11-10 导出',
                        ['部件类型', '型号', '单价 (元)', '价格类型', '映射方法', '核对时间', '来源链接'],
                        components, ['单价 (元)'], visible=6, status=3))
    counts = {t['key']: len(t['rows']) for t in tables}
    if not points or any(not count for count in counts.values()):
        raise ValueError('数据库快照缺少必需的表或工作点')
    return {'tables': tables, 'points': points}, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    csv.field_size_limit(20_000_000)
    data, counts = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode(), mtime=0))
    for t in data['tables']:
        if t['status'] >= 0:
            print(t['key'], dict(Counter(r[t['status']] for r in t['rows'])))
    print(counts, 'working_points', sum(map(len, data['points'])))


if __name__ == '__main__':
    main()
