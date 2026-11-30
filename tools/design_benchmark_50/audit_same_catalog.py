"""Independently audit fixed inputs, component identity and paired score provenance."""
import json
import statistics
from collections import Counter
from pathlib import Path

import run_benchmark as b
import run_same_catalog as s


def main():
    out=s.OUT
    records={p.stem:s.read(p) for p in (out/'records').glob('*.json')}
    cases={c['case_id']:c for c in b.load_cases()}
    assert set(records)==set(cases), 'All 50 cases, including failures, must be present'
    catalog=s.read(out/'candidate_map.json')
    identity_counts=Counter((r['MotorBrand'],r['MotorModel'],r['PropModel'],int(float(r['VoltageV']))) for r in catalog.values())
    identities=set(identity_counts)
    duplicate_selections=[]
    checks=Counter(); fingerprints=Counter(); models=Counter(); usage=Counter()
    for cid,c in cases.items():
        r=records[cid]
        assert r['gold_task']==c
        for response in (out/'calls'/cid).glob('*_response.json'):
            rr=s.read(response)
            for attempt in rr['attempts']:
                if attempt.get('success'):
                    models[attempt['model_returned']]+=1
                    fingerprints[attempt.get('system_fingerprint')]+=1
                for key in ('prompt_tokens','completion_tokens','total_tokens','prompt_cache_hit_tokens','prompt_cache_miss_tokens'):
                    usage[key]+=(attempt.get('usage') or {}).get(key,0)
        for arm in ('flyeval','llm_catalog'):
            a=r[arm]; conf=a.get('config'); ev=a.get('evaluation') or {}
            if conf:
                identity=(conf['brand'],conf['model'],conf['prop'],int(conf['cells']))
                assert identity in identities, (cid,arm,'outside catalog')
                if identity_counts[identity]>1:
                    duplicate_selections.append({'case_id':cid,'arm':arm,'identity':identity,'rows':identity_counts[identity]})
                checks['exact_catalog_identity']+=1
                if arm=='llm_catalog':
                    row=catalog[a['choice']['candidate_id']]
                    assert identity==(row['MotorBrand'],row['MotorModel'],row['PropModel'],int(float(row['VoltageV'])))
                    assert conf['capacity_mah']==a['choice']['battery_capacity_mah']
                    assert conf['frame_mm']==a['choice']['frame_mm']
                else:
                    assert conf==s.candidate_config(a['engine']['candidates'][0])
                if ev.get('request'):
                    expected=b.forward_request(c,conf['brand'],conf['model'],conf['prop'],conf['cells'],
                                               float(conf['capacity_mah']),float(conf['frame_mm']),conf['battery_type'])
                    assert ev['request']==expected, (cid,arm,'evaluation changed inputs')
                    checks['unaltered_common_evaluator_inputs']+=1
            raw=ev.get('raw') or {}; result=raw.get('result') or {}
            strict=bool(conf and conf['battery_type']==c['battery_type'] and raw.get('success')
                        and result.get('hover_time_min') is not None
                        and float(result['hover_time_min'])>=float(c['hover_min'])
                        and not result.get('safety_warnings'))
            assert strict==bool(ev.get('strict_pass')), (cid,arm,'score disagreement')
            checks['independent_score_agreement']+=1
    assert s.read(out/'database_verification.json')['unchanged'], 'Database changed'
    manifest=s.read(out/'manifest.json')
    for filename,expected in manifest['code_sha256'].items():
        assert s.sha(b.SITE/filename)==expected, filename
    # EnduranceEval.php defines power_mass_total = power_combo_mass_total + battery_mass.
    # Correct the auxiliary metric uniformly: do NOT subtract battery a second time.
    # Preserve initial derived values; raw requests/responses and primary outcomes stay intact.
    metric_log=[]
    for cid,r in records.items():
        for arm in ('flyeval','llm_catalog'):
            e=r[arm].get('evaluation') or {}
            result=(e.get('raw') or {}).get('result') or {}
            if not e.get('calculated') or result.get('power_mass_kg') is None:
                continue
            fields=['remaining_after_power_and_battery_kg','mass_nonnegative','frame_mass_reserve_pass','strict_with_frame_reserve']
            before=e.get('initial_mass_metrics') or {key:e.get(key) for key in fields}
            e['initial_mass_metrics']=before
            remaining=float(cases[cid]['allup_weight_kg'])-float(result['power_mass_kg'])
            reserve=remaining>=.16*float(cases[cid]['allup_weight_kg'])-1e-8
            e.update(remaining_after_power_and_battery_kg=remaining,mass_nonnegative=remaining>=0,
                     frame_mass_reserve_pass=reserve,strict_with_frame_reserve=bool(e.get('strict_pass') and reserve))
            metric_log.append({'case_id':cid,'arm':arm,'initial':before,'corrected':{key:e[key] for key in fields}})
        s.save(out/'records'/(cid+'.json'),r)
    s.save(out/'mass_metric_correction.json',{
        'reason':'EnduranceEval power_mass_kg already includes the battery; the initial auxiliary statistic subtracted it twice.',
        'correct_formula':'allup_weight_kg - result.power_mass_kg',
        'initial_values_preserved_in_records':True,'all_raw_requests_responses_and_primary_scores_unchanged':True,
        'postprocessor_sha256':s.sha(Path(__file__)),'corrections':metric_log})
    s.reporting()
    margin_diagnostics={}
    for arm in ('flyeval','llm_catalog'):
        ratios=[]; precise_pass=0; buffer_pass=0; prices=0
        for cid,r in records.items():
            e=r[arm].get('evaluation') or {}; conf=r[arm].get('config') or {}
            if conf.get('unit_price_cny') and float(conf['unit_price_cny'])>0:
                prices+=1
            t=e.get('precise_hover_time_min')
            if t is not None and e.get('calculated'):
                ratio=float(t)/float(cases[cid]['hover_min']); ratios.append(ratio)
                safe=e.get('battery_type_match') and not e.get('safety_warnings')
                precise_pass+=bool(safe and ratio>=1)
                buffer_pass+=bool(safe and ratio>=1.05)
        margin_diagnostics[arm]={'strict_at_two_decimal_time':precise_pass,
            'strict_with_5pct_predicted_time_buffer':buffer_pass,
            'median_predicted_time_to_target_ratio':statistics.median(ratios) if ratios else None,
            'known_motor_unit_prices':prices}
    audit={'status':'passed','tasks':50,'checks':dict(checks),'model_returned_counts':dict(models),
           'system_fingerprint_counts':dict(fingerprints),'usage_all_attempts':dict(usage),
           'catalog_rows':len(catalog),'unique_component_combinations':len(identities),
           'duplicate_identity_selections':duplicate_selections,
           'database_unchanged':True,'frozen_code_unchanged':True,
           'auxiliary_mass_metric_corrected':True,'audit_code_sha256':s.sha(Path(__file__))}
    audit['prediction_margin_diagnostics']=margin_diagnostics
    s.save(out/'audit.json',audit)
    summary=s.summary(list(records.values()))
    lines=['# 结果诊断与复核','',
           '本文件在全部实验结束后生成；不修改任何选型结果。','',
           f"复核通过：50 条任务，{checks['exact_catalog_identity']} 套配置精确来自同一目录，{checks['unaltered_common_evaluator_inputs']} 次复算未改写原方案或任务参数，100 个严格达标判定独立重算一致。",'',
           f"数据库快照及冻结代码哈希均未改变。API实际返回模型：`{dict(models)}`；指纹：`{dict(fingerprints)}`。",'',
           f"目录为 {len(catalog)} 条原始记录，对应 {len(identities)} 个不同电机—旋桨—电压组合；未在看到结果后删改重复行。选择到重复身份组合的次数为 {len(duplicate_selections)}，详情见 audit.json；前向评估器仍按其原有数据库查询行为处理。",'',
           f"含重试的全部调用消耗：输入 {usage['prompt_tokens']:,} tokens，输出 {usage['completion_tokens']:,} tokens；输入缓存命中 {usage['prompt_cache_hit_tokens']:,}。没有读取或公开模型密钥。",'',
           '质量预算统计经复核修正：评估器的 power_mass_kg 已包含电池，因此剩余质量=总重−power_mass_kg，不能再扣一次电池。修正统一应用于两组，不影响配置、原始模型输出、复算结果或主要达标率；初始辅助统计保存在 initial_mass_metrics，变更明细见 mass_metric_correction.json。','',
           '## 失败类型（互斥分类）','','|组别|未得到可计算配置|续航不足且告警|仅续航不足|续航够但告警|电池类型不符|严格达标|','|---|---:|---:|---:|---:|---:|---:|']
    for arm,label in [('flyeval','FlyEval'),('llm_catalog','同库大模型')]:
        counts=Counter()
        for r in records.values():
            e=r[arm].get('evaluation') or {}
            if not e.get('calculated'): kind='no_calc'
            elif not e.get('battery_type_match'): kind='battery'
            elif not e.get('hover_target_met') and e.get('safety_warnings'): kind='both'
            elif not e.get('hover_target_met'): kind='endurance'
            elif e.get('safety_warnings'): kind='warnings'
            else: kind='pass'
            counts[kind]+=1
        lines.append('|'+label+'|'+'|'.join(str(counts[k]) for k in ['no_calc','both','endurance','warnings','battery','pass'])+'|')
    lines+=['','## 时长精度与余量敏感性','','|组别|按两位小数时长严格达标|另要求至少5%预测续航余量|预测时长/目标中位数|已知电机单价的方案数|',
            '|---|---:|---:|---:|---:|']
    for arm,label in [('flyeval','FlyEval'),('llm_catalog','同库大模型')]:
        m=margin_diagnostics[arm]
        lines.append(f"|{label}|{m['strict_at_two_decimal_time']}/50|{m['strict_with_5pct_predicted_time_buffer']}/50|{m['median_predicted_time_to_target_ratio']:.3f}|{m['known_motor_unit_prices']}/50|")
    lines+=['','5%余量只是后验阈值敏感性分析，没有重新选型，不等于在建模误差下获得95%可靠性保证。价格覆盖不足且没有预算约束时，不据此比较整机成本。','']
    lines+=['','## 按配对结果查看案例','','每类按任务编号展示前两条，用于定位差异，不代表该类全部情况。所有 50 条均列于总报告和 CSV。','']
    groups={k:[] for k in ['双方达标','仅FlyEval达标','仅大模型达标','双方未达标']}
    for cid,r in sorted(records.items()):
        a=r['flyeval'].get('evaluation',{}).get('strict_pass',False)
        d=r['llm_catalog'].get('evaluation',{}).get('strict_pass',False)
        key='双方达标' if a and d else '仅FlyEval达标' if a else '仅大模型达标' if d else '双方未达标'
        groups[key].append(r)
    for key,subset in groups.items():
        lines += [f'### {key}（{len(subset)} 条）','']
        for r in subset[:2]:
            lines += [f"**{r['case_id']}：{r['gold_task']['scenario']}，目标 {r['gold_task']['hover_min']} 分钟。**",'']
            for arm,label in [('flyeval','FlyEval'),('llm_catalog','同库大模型')]:
                a=r[arm]; c=a.get('config') or {}; e=a.get('evaluation') or {}
                lines.append(f"- {label}：{c.get('brand','无')} {c.get('model','')}；{c.get('prop','')}；{c.get('cells','')}S {c.get('capacity_mah','')}mAh；机架 {c.get('frame_mm','')}mm。复算 {e.get('hover_time_min','无')} 分钟；安全告警 {len(e.get('safety_warnings') or [])} 条。")
                if arm=='llm_catalog' and a.get('choice'):
                    lines.append(f"- 大模型原始理由：{a['choice'].get('reason','')}。")
            lines.append('')
    lines+=['## 对写论文的直接含义','',
        '应同时报告大模型获胜和 FlyEval 获胜的案例，并保留双方失败的任务。若 V2 存在系统性续航不足，应先定位逆向容量计算与前向模型是否一致；任何修复都要作为新版本，在独立任务上验证，不能替换本轮的原始结果。','',
        '数据库缺少本地原始曲线表是本轮重要限制；这次实验验证的是当前数据库和当前算法版本。补齐实测曲线、加入误差裕度或预算约束，均应另立实验协议。','',
        '当前对照把需求理解控制为共享步骤；两组差异主要来自选型机制及其计算能力。多轮澄清、模型升级或检索策略贡献需要分别消融，不能从本轮直接推断。','']
    (out/'analysis.md').write_text('\n'.join(lines),encoding='utf-8')
    note='\n质量预算统计已按评估器字段的实际含义复核：power_mass_kg 已包含电池，剩余质量=总重−power_mass_kg。初始重复扣除电池的辅助统计已统一修正，原值和修正明细保留于记录和 mass_metric_correction.json；主要达标率及所有配置、模型回答、原始复算结果均未改变。\n'
    report_path=out/'report.md'
    report_path.write_text(report_path.read_text(encoding='utf-8')+note,encoding='utf-8')
    print(json.dumps(audit,ensure_ascii=False))


if __name__=='__main__':
    main()
