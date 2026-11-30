"""Paired, read-only same-model/full-catalog selection experiment (resumable)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import shutil
import statistics
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import run_benchmark as b

OUT = b.SITE / 'artifacts/same-model-same-catalog-20261105'
BRIDGE = b.HERE / 'same_catalog_bridge.php'


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def normalize(value):
    return str(value).strip().lower().replace('*', '')


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    raw_path = OUT / 'catalog_raw.json'
    # Refresh the initial export once to include all snapshot metadata.
    if not raw_path.exists() or 'curve_table_counts' not in read(raw_path):
        save(raw_path, b.php_json(BRIDGE, ('catalog',)))
    raw = read(raw_path)
    prices = {(r['brand'], r['model']): r for r in raw['motor_prices']}
    manual = {(r['brand'], r['model']): r for r in raw['manual_prices']}
    catalog = {}
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    fields = list(raw['rows'][0])
    writer.writerow(['candidate_id'] + fields + ['unit_price_cny', 'sale_status'])
    for i, row in enumerate(raw['rows'], 1):
        cid = f'C{i:04d}'
        key = (normalize(row['MotorBrand']), normalize(row['MotorModel']))
        price = manual.get(key, {}).get('price_cny')
        if price is None:
            price = prices.get(key, {}).get('price_cny')
        status = 'delisted' if prices.get(key, {}).get('delisted') == '1' else ('available' if price else 'no_price')
        catalog[cid] = dict(row, candidate_id=cid, unit_price_cny=price, sale_status=status)
        writer.writerow([cid] + [row[f] for f in fields] + [price or '', status])
    text = stream.getvalue()
    # Curves are included only if present; no target-dependent filtering or ranking.
    curves = raw.get('curves') or {}
    if curves:
        text += '\nCURVES_JSON (thrust_kg,current_a,throttle)\n' + json.dumps(curves, ensure_ascii=False, separators=(',', ':'))
    (OUT / 'catalog_for_llm.csv').write_text(text, encoding='utf-8')
    save(OUT / 'candidate_map.json', catalog)
    shutil.copyfile(b.CASES, OUT / 'cases.csv')
    manifest_path = OUT / 'manifest.json'
    code_files = [BRIDGE, Path(__file__), b.FORWARD,
                  b.SITE / 'php/selection_v2_engine.php', b.SITE / 'php/EnduranceEval.php',
                  b.SITE / 'php/SelectionV2AiParse.php', b.SITE / 'php/config/selection_v2_defaults.json',
                  b.SITE / 'php/battery_profiles.php', b.SITE / 'php/selection_v2_preferences.php']
    hashes = {str(p.relative_to(b.SITE)): sha(p) for p in code_files}
    if not manifest_path.exists():
        save(manifest_path, {
            'created_at_utc': datetime.now(timezone.utc).isoformat(),
            'model': b.php_json(BRIDGE, ('metadata',)), 'temperature': 0.1,
            'catalog_snapshot_sha256': sha(raw_path), 'catalog_digest': digest(raw),
            'catalog_prompt_sha256': sha(OUT / 'catalog_for_llm.csv'),
            'cases_sha256': sha(OUT / 'cases.csv'), 'code_sha256': hashes,
            'catalog_rows': len(catalog), 'unique_combinations': len({(r['MotorBrand'], r['MotorModel'], r['PropModel'],r['VoltageV']) for r in raw['rows']}),
            'curve_table_counts': raw['curve_table_counts'], 'curve_keys_available': len(curves),
            'protocol': {
                'tasks': '50 existing synthetic briefs, ten domains; Top-1 only',
                'shared_parser': 'production parser system prompt via the same logged model adapter; no local fallback',
                'A': 'shared parsed requirements -> current production V2 defaults -> first candidate',
                'B': 'same shared parsed requirements -> same LLM + full frozen catalog -> one candidate ID',
                'catalog_scope': 'remodel_uavprop10k_test; data_select=9; all 2235 rows; price joins and available current/thrust curves',
                'battery': 'shared battery profiles; capacity/frame are designed numeric parameters, not database battery SKUs',
                'evaluator': 'unchanged EnduranceEval on original gold task operating conditions, after selection only',
                'llm_tools': 'no evaluator feedback, no executable calculator, no external retrieval',
                'retry': 'one retry on API/transport failure only; no retry for invalid JSON, bad choice or failed performance',
                'primary': 'matching requested battery type AND successful forward calculation AND UI-rounded hover_time_min >= target AND no safety_warnings',
                'supplementary': 'mass feasibility, also reserving 16% all-up mass for frame; paired outcomes; no real flight claim',
                'repeats_per_task': 1,
            }})
    else:
        manifest = read(manifest_path)
        if manifest['catalog_digest'] != digest(raw) or manifest['code_sha256'] != hashes:
            raise RuntimeError('Snapshot/code changed after protocol freeze; start a separate experiment')
    return raw, catalog, text


def call_model(messages, path):
    if path.exists():
        return read(path)
    attempts = []
    for i in range(2):
        try:
            response = b.php_json(BRIDGE, ('model',), payload={'messages': messages}, timeout=200)
        except Exception as exc:
            response = {'success': False, 'error': type(exc).__name__}
        attempts.append(response)
        if response.get('success'):
            break
    record = dict(attempts[-1], attempt_count=len(attempts), attempts=attempts)
    save(path, record)
    return record


def req_case(req):
    return {'airframe': str(req['copter_type']), 'allup_weight_kg': str(req['total_weight']),
            'hover_min': str(req['hover_time']), 'altitude_m': str(req['altitude']),
            'purpose_index': str(req['design_purpose']), 'battery_type': str(req['battery_type'])}


def parse_valid(req):
    try:
        c = req_case(req)
        return (c['airframe'] in b.AIRFRAME and c['battery_type'] in b.BATTERY
                and int(req['weight_sign']) == 0
                and all(math.isfinite(float(c[k])) for k in ('allup_weight_kg', 'hover_min', 'altitude_m', 'purpose_index')))
    except (KeyError, TypeError, ValueError):
        return False


def evaluated(c, config):
    if not config:
        return {'error': 'no_configuration', 'strict_pass': False}
    try:
        capacity, frame = float(config['capacity_mah']), float(config['frame_mm'])
        if not all(math.isfinite(x) and x > 0 for x in (capacity, frame)):
            raise ValueError('invalid capacity/frame')
        if config['battery_type'] not in b.BATTERY:
            raise ValueError('invalid battery type')
        request = b.forward_request(c, config['brand'], config['model'], config['prop'],
                                    config['cells'], capacity, frame, config['battery_type'])
        raw = b.php_json(b.FORWARD, payload=request, timeout=90)
        result = raw.get('result') or {}
        t = result.get('hover_time_min')
        calc = bool(raw.get('success'))
        battery_match = config['battery_type'] == c['battery_type']
        meets = bool(calc and t is not None and float(t) >= float(c['hover_min']))
        warnings = result.get('safety_warnings') or []
        mass_remaining = None
        if calc and result.get('power_mass_kg') is not None and result.get('estimated_battery_mass_kg') is not None:
            mass_remaining = float(c['allup_weight_kg']) - float(result['power_mass_kg']) - float(result['estimated_battery_mass_kg'])
        strict = bool(calc and battery_match and meets and not warnings)
        return {'request': request, 'raw': raw, 'calculated': calc, 'battery_type_match': battery_match,
                'hover_time_min': t, 'precise_hover_time_min': result.get('hover_perf', {}).get('time_min'),
                'hover_target_met': meets, 'safety_warnings': warnings,
                'strict_pass': strict, 'remaining_after_power_and_battery_kg': mass_remaining,
                'mass_nonnegative': mass_remaining is not None and mass_remaining >= 0,
                'frame_mass_reserve_pass': mass_remaining is not None and mass_remaining >= .16 * float(c['allup_weight_kg']) - 1e-8,
                'strict_with_frame_reserve': strict and mass_remaining is not None and mass_remaining >= .16 * float(c['allup_weight_kg']) - 1e-8}
    except Exception as exc:
        return {'error': type(exc).__name__ + ': ' + str(exc)[:180], 'strict_pass': False}


def candidate_config(candidate):
    if not candidate:
        return None
    m, bat, a = candidate['motor'], candidate['battery'], candidate['aircraft']
    return {'brand': m['brand'], 'model': m['model'], 'prop': candidate['propeller']['model'],
            'cells': m['voltage_s'], 'esc': candidate['esc']['model'], 'battery_type': bat['type'],
            'capacity_mah': bat['capacity_mah'], 'frame_mm': a['frame_mm'], 'unit_price_cny': m.get('unit_price_cny')}


def selection_messages(c, req, raw, text):
    system = (
        '你是多旋翼动力选型工程师。根据给定任务，在附带完整数据库中选出一个最佳动力组合并设计电池容量和机架尺寸。'
        '只输出JSON，字段candidate_id,battery_type,battery_capacity_mah,frame_mm,reason,uncertainties。'
        'candidate_id必须逐字引用表内ID；电机/旋桨/电压/电调绑定该行，不可编造或替换。'
        'battery_type必须符合需求，battery_capacity_mah和frame_mm为正数，允许自行设计，不代表商品SKU。'
        '总重包含电池和设备，不能用增大电池突破总重；无法满足所有条件时仍返回最接近的一个方案，明确风险。'
        '优先满足续航目标、电流利用率<=80%、推重比>=1.2，兼顾任务用途、动力质量、效率及工程余量。'
        '无预算要求不必追求最低价格。不要声称调用过评估器。仅一次选择，无外部计算或验证工具。'
        '数据说明：VoltageV实际上是串数S；MaxThrustKg实际上单位g，需除1000得到kg；'
        'MassMotPropESC是单组电机+桨+电调kg；PropDiaInch为英寸；MotorKV为rpm/V；'
        'MaxCurrent为A，MaxSpeed为rpm，MaxThrustEff为g/W；'
        'tKgiAp2,tKgiAp1,tKgiAp0定义参考条件下单桨电流I=a*T^2+b*T+c，T单位kg；'
        'truCoef为推力修正系数；数据库并非每行有完整实测曲线，若给出曲线可优先利用。'
        '参考电压4V/节，环境参考海平面25摄氏度；需考虑海拔和实际电压。'
        '电池采用给出的battery_profiles，与FlyEval一致；普通开放机架、气动系数2.4，机载辅助电流0.6A；'
        '估算总重预算时机架预留16%总重，动力装机质量可用N*MassMotPropESC*1.05。'
        '以下为无预筛选、无任务评分、无排序推荐的全库快照，共' + str(len(raw['rows'])) + '行。\n'
        + 'battery_profiles=' + json.dumps(raw['battery_profiles'], ensure_ascii=False, separators=(',', ':'))
        + '\nFULL_CATALOG_CSV\n' + text)
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': json.dumps({
        'original_task': b.prompt(c), 'shared_confirmed_requirements': req,
        'instruction': '请从上面的完整数据库选择一个候选，输出JSON。'}, ensure_ascii=False)}]


def run_case(c, raw, catalog, text):
    start = time.perf_counter()
    dest = OUT / 'records' / (c['case_id'] + '.json')
    if dest.exists():
        return read(dest)
    pdir = OUT / 'calls' / c['case_id']
    pm_path = pdir / 'parser_messages.json'
    if not pm_path.exists():
        save(pm_path, b.php_json(BRIDGE, ('parser_messages',), {'prompt': b.prompt(c)}))
    parsed = call_model(read(pm_path)['messages'], pdir / 'parser_response.json')
    design = b.parse_direct(parsed.get('content')) or {}
    req = design.get('requirements') or {}
    record = {'case_id': c['case_id'], 'domain': c['domain'], 'gold_task': c,
              'shared_requirements': req, 'parser_valid': parse_valid(req),
              'parser_model': parsed.get('model_returned'), 'parser_elapsed_sec': parsed.get('elapsed_sec'),
              'flyeval': {}, 'llm_catalog': {}}
    if parse_valid(req):
        pc = req_case(req)
        record['parser_all_fields_match'] = all(str(pc[k]) == str(c[k]) if k in ('airframe','battery_type')
            else abs(float(pc[k]) - float(c[k])) < 1e-6 for k in pc)
        key = b.selector_key(pc)
        t = time.perf_counter()
        engine = b.php_json(BRIDGE, ('select',), {'key': key})
        config = candidate_config((engine.get('candidates') or [None])[0])
        record['flyeval'] = {'selector_key': key, 'engine': engine, 'config': config,
                             'selection_elapsed_sec': time.perf_counter() - t,
                             'evaluation': evaluated(c, config)}
        messages = selection_messages(c, req, raw, text)
        # The system prompt is shared by all tasks; keep once plus its hash in each call.
        sys_path = OUT / 'selection_system_prompt.txt'
        if not sys_path.exists():
            sys_path.write_text(messages[0]['content'], encoding='utf-8')
        save(pdir / 'selection_user_message.json', messages[1])
        response = call_model(messages, pdir / 'selection_response.json')
        choice = b.parse_direct(response.get('content'))
        row = catalog.get(str((choice or {}).get('candidate_id')))
        config = None
        if row and choice:
            config = {'candidate_id': row['candidate_id'], 'brand': row['MotorBrand'], 'model': row['MotorModel'],
                      'prop': row['PropModel'], 'cells': int(float(row['VoltageV'])), 'esc': row['RecESC'],
                      'battery_type': choice.get('battery_type'), 'capacity_mah': choice.get('battery_capacity_mah'),
                      'frame_mm': choice.get('frame_mm'), 'unit_price_cny': row['unit_price_cny']}
        record['llm_catalog'] = {'choice': choice, 'catalog_match': bool(row), 'config': config,
            'model': response.get('model_returned'), 'response_id': response.get('response_id'),
            'system_fingerprint': response.get('system_fingerprint'), 'selection_elapsed_sec': response.get('elapsed_sec'),
            'usage': response.get('usage'), 'system_prompt_sha256': sha(sys_path),
            'evaluation': evaluated(c, config)}
    record['elapsed_sec'] = round(time.perf_counter() - start, 3)
    save(dest, record)
    return record


def summary(records):
    sums = {}
    for arm in ('flyeval', 'llm_catalog'):
        evs = [r[arm].get('evaluation') or {} for r in records]
        sums[arm] = {key: sum(bool(e.get(key)) for e in evs) for key in (
            'calculated','hover_target_met','strict_pass','mass_nonnegative','frame_mass_reserve_pass','strict_with_frame_reserve')}
        sums[arm]['configurations'] = sum(bool(r[arm].get('config')) for r in records)
        sums[arm]['safety_warning_cases'] = sum(bool(e.get('safety_warnings')) for e in evs)
        times = [r[arm].get('selection_elapsed_sec') for r in records if r[arm].get('selection_elapsed_sec') is not None]
        sums[arm]['median_selection_sec'] = statistics.median(times) if times else None
    pairs = Counter()
    for r in records:
        a = bool(r['flyeval'].get('evaluation', {}).get('strict_pass'))
        d = bool(r['llm_catalog'].get('evaluation', {}).get('strict_pass'))
        pairs[('both_pass' if a and d else 'flyeval_only' if a else 'llm_only' if d else 'both_fail')] += 1
    discordant = pairs['flyeval_only'] + pairs['llm_only']
    p = min(1., 2 * sum(math.comb(discordant, k) for k in range(min(pairs['flyeval_only'], pairs['llm_only']) + 1)) / 2**discordant) if discordant else 1.
    return {'n': len(records), 'parser_valid': sum(r['parser_valid'] for r in records),
            'parser_all_fields_match': sum(r.get('parser_all_fields_match',False) for r in records),
            'arms': sums, 'paired': dict(pairs), 'mcnemar_exact_two_sided_p': p}


def reporting():
    records = sorted([read(p) for p in (OUT / 'records').glob('*.json')], key=lambda r: r['case_id'])
    s = summary(records)
    manifest = read(OUT / 'manifest.json')
    rows = []
    for r in records:
        c = r['gold_task']
        for arm in ('flyeval', 'llm_catalog'):
            conf = r[arm].get('config') or {}
            ev = r[arm].get('evaluation') or {}
            fr = (ev.get('raw') or {}).get('result') or {}
            rows.append(dict(case_id=r['case_id'],domain=r['domain'],scenario=c['scenario'],arm=arm,
                task_weight_kg=c['allup_weight_kg'],target_hover_min=c['hover_min'],altitude_m=c['altitude_m'],
                **conf, calculated=ev.get('calculated',False),predicted_hover_min=ev.get('hover_time_min'),
                thrust_ratio=fr.get('thrust_ratio'),current_usage_pct=fr.get('current_usage_pct'),
                strict_pass=ev.get('strict_pass',False),frame_reserve_pass=ev.get('frame_mass_reserve_pass',False),
                remaining_mass_kg=ev.get('remaining_after_power_and_battery_kg'),
                warnings=json.dumps(ev.get('safety_warnings',[]),ensure_ascii=False),
                llm_reason=(r[arm].get('choice') or {}).get('reason','')))
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT / 'configuration_comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys); writer.writeheader(); writer.writerows(rows)
    save(OUT / 'report.json', dict(s, manifest=manifest))
    n = len(records)
    a, d = s['arms']['flyeval'], s['arms']['llm_catalog']
    lines = ['# 同一大模型、同一数据库的动力选型对比实验', '',
        f"模型：`{manifest['model']['model']}`；温度 0.1；本次完成 {n}/50 条任务，每条任务一次选择，比较首选配置。", '',
        '本报告记录真实 API 调用和软件性能复算。任务为合成任务；不代表专家认可、台架或飞行达标。', '',
        '## 对照设置', '',
        '- A（FlyEval）：同一大模型按现有生产提示词解析任务，共享解析结果 → 当前 V2 默认算法 → Top-1。',
        '- B（同库大模型）：完全相同的共享解析结果及原始明确需求 → 同一大模型读取全部 2,235 条候选及电池/价格资料 → 返回精确候选 ID、容量和机架尺寸。',
        '- 两组的电机、桨、电压和电调均绑定数据库组合；电池容量和机架尺寸是设计参数，没有伪称存在电池商品库。',
        '- B 未获得 V2 候选、评分或评估器反馈；没有外部计算工具。A 内部使用工程计算和排序，这是实验自变量。',
        '- 两组均在选定方案之后调用同一个未修改的 EnduranceEval，使用原始任务总重、海拔和电池要求。',
        '- 全量数据库原始值、候选 ID 映射、提示词、每次模型响应/用量及完整复算请求/响应均已保存。',
        f"- 当前本地曲线表状态：`{manifest['curve_table_counts']}`；V2可用曲线键 {manifest['curve_keys_available']}。未使用另一个有更多数据的远程库。", '',
        '## 结果', '', '|指标|A：FlyEval|B：同库大模型|','|---|---:|---:|']
    for key,label in [('configurations','返回配置'),('calculated','统一评估器可计算'),('hover_target_met','预测悬停达到目标'),('strict_pass','预测严格达标'),
                      ('safety_warning_cases','有安全告警'),('frame_mass_reserve_pass','预留16%机架质量后仍满足质量预算'),('strict_with_frame_reserve','严格达标且通过机架质量预留检查')]:
        lines.append(f'|{label}|{a[key]}/{n}|{d[key]}/{n}|')
    lines += ['', '严格达标定义：请求电池类型一致、前向计算成功、界面显示的悬停时长不低于目标、无 safety_warnings。时长采用评估器界面的一位小数；原始更高精度值也保存在记录中。额外质量检查是补充指标，并非原评估器的全部安全性证明。', '',
        f"共享解析：有效 {s['parser_valid']}/{n}，核心字段与原始任务全部一致 {s['parser_all_fields_match']}/{n}。", '',
        f"配对结果：双方达标 {s['paired'].get('both_pass',0)}，仅 FlyEval 达标 {s['paired'].get('flyeval_only',0)}，仅大模型达标 {s['paired'].get('llm_only',0)}，双方未达标 {s['paired'].get('both_fail',0)}。", '',
        f"严格达标差值：{(a['strict_pass']-d['strict_pass'])/n*100:+.1f} 个百分点；精确双侧 McNemar p={s['mcnemar_exact_two_sided_p']:.4g}（仅描述当前固定50条合成任务的配对结果）。", '',
        f"选型步骤耗时中位数（不含共享解析和后验复算）：A {a['median_selection_sec']:.2f}s；B {d['median_selection_sec']:.2f}s。B包含传输完整候选上下文的成本，A为本地算法时间。", '',
        '## 逐领域结果', '', '|领域|任务数|FlyEval严格达标|同库大模型严格达标|','|---|---:|---:|---:|']
    for domain in dict.fromkeys(r['domain'] for r in records):
        subset=[r for r in records if r['domain']==domain]; ds=summary(subset)
        lines.append(f"|{domain}|{len(subset)}|{ds['arms']['flyeval']['strict_pass']}|{ds['arms']['llm_catalog']['strict_pass']}|")
    lines += ['', '## 解释边界与论文用法', '',
        '这项对照回答：在固定候选信息和共享需求理解后，工程选型算法与同一LLM直接选型的首选方案，在同一个性能模型下有何差别。它不单独证明大模型比人工差，也不证明真实飞行性能。', '',
        '一次采样不足以估计LLM随机波动；温度0.1仍可能产生差异。模型别名相同不保证服务端权重永远固定，响应返回的模型标识、指纹和请求ID已保留。', '',
        '任务已包含清楚的数值要求，没有研究多轮澄清；未建立每条任务的可行解真值，因此未达标不能自动归因于推理错误或任务物理不可行。', '',
        'A和后验评估器共享工程假设，存在模型同源优势。应进一步增加独立性能模型、专家盲评、台架或实飞验证；不能把本结果写为实际安全保证。', '',
        '此轮没有预算约束，价格只作已知属性保留，不据此声称验证了成本优化。需要成本贡献时应新增带预算、同样条件的独立任务。', '',
        '## 逐条配置', '',
        '完整参数见 configuration_comparison.csv，每个任务各两行；下表保留电机、桨、电池容量、复算时长和严格达标。', '',
        '|任务|目标min|A：FlyEval配置|A复算min /达标|B：同库LLM配置|B复算min /达标|', '|---|---:|---|---|---|---|']
    for r in records:
        vals=[]
        for arm in ('flyeval','llm_catalog'):
            conf=r[arm].get('config') or {}; ev=r[arm].get('evaluation') or {}
            label=f"{conf.get('brand','—')} {conf.get('model','')} / {conf.get('prop','')} / {conf.get('cells','')}S {conf.get('capacity_mah','')}mAh"
            vals += [label.replace('|','/'), f"{ev.get('hover_time_min','—')} / {'是' if ev.get('strict_pass') else '否'}"]
        lines.append(f"|{r['case_id']}|{r['gold_task']['hover_min']}|"+'|'.join(vals)+'|')
    (OUT/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(s,ensure_ascii=False),flush=True)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--limit',type=int,default=50); ap.add_argument('--workers',type=int,default=3)
    ap.add_argument('--report-only',action='store_true'); args=ap.parse_args()
    if args.report_only:
        reporting(); return
    raw,catalog,text=prepare()
    print(json.dumps({'catalog_rows':len(catalog),'catalog_chars':len(text),'curves':raw['curve_table_counts']},ensure_ascii=False),flush=True)
    cases=b.load_cases()[:args.limit]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(run_case,c,raw,catalog,text):c for c in cases}
        for f in as_completed(futures):
            c=futures[f]
            try:
                r=f.result(); print(c['case_id'], 'A',r['flyeval'].get('evaluation',{}).get('strict_pass'),
                                       'B',r['llm_catalog'].get('evaluation',{}).get('strict_pass'),flush=True)
            except Exception as exc:
                save(OUT/'errors'/(c['case_id']+'.json'),{'error':type(exc).__name__,'message':str(exc)[:250]})
                print(c['case_id'],'ERROR',type(exc).__name__,flush=True)
    current=b.php_json(BRIDGE,('catalog',))
    save(OUT/'database_verification.json',{'verified_at_utc':datetime.now(timezone.utc).isoformat(),
         'snapshot_digest':digest(raw),'current_digest':digest(current),'unchanged':digest(raw)==digest(current)})
    reporting()


if __name__=='__main__':
    main()
