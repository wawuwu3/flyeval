"""Paired prompt-block and validator ablations on the frozen requirements benchmark.

Commands: test, prepare, run, report. All model calls logged through the existing
credential-hiding bridge. Gold is used only by scoring, never prompt construction.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import importlib.util
import json
import random
import re
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent
PARENT = HERE if (HERE/'benchmark.jsonl').exists() else SITE/'artifacts/requirement-constraints-20261116'
OUT = PARENT/'ablation'
spec = importlib.util.spec_from_file_location('frozen_requirements', PARENT/'experiment.py')
EXP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(EXP)

ARMS = ['full', 'no_semantics', 'no_units', 'no_policy']
REMOVALS = {'full': set(), 'no_semantics': {2, 4, 5, 6},
            'no_units': {3}, 'no_policy': {1, 7, 8, 9}}
LABELS = {'full': '完整方法', 'no_semantics': '去掉语义口径细则',
          'no_units': '去掉单位换算细则', 'no_policy': '去掉缺失与冲突处理细则',
          'full_raw': '完整提示，去掉通用校验'}


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def prompt_for(arm):
    blocks = re.findall(r'(?m)^(\d+)\. ([^\n]+)', EXP.STRUCTURED_RULES)
    if [int(n) for n, _ in blocks] != list(range(1, 10)):
        raise RuntimeError('Frozen rule blocks changed')
    if arm == 'full':
        return EXP.CONTRACT + EXP.STRUCTURED_RULES
    retained = [f'{n}. {text}' for n, text in blocks if int(n) not in REMOVALS[arm]]
    return EXP.CONTRACT + '\n按任务规范逐字段核对：\n' + '\n'.join(retained) + '\n'


def cases():
    return [json.loads(s) for s in (PARENT/'benchmark.jsonl').read_text(encoding='utf-8').splitlines()]


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUT/'manifest.json'
    prompts = {a: prompt_for(a) for a in ARMS}
    prompt_hashes = {a: hashlib.sha256(p.encode()).hexdigest() for a, p in prompts.items()}
    parent = EXP.read(PARENT/'manifest.json')
    if manifest.exists():
        old = EXP.read(manifest)
        if (old['source_sha256'] != sha(Path(__file__))
                or old['benchmark_sha256'] != sha(PARENT/'benchmark.jsonl')
                or old['prompt_sha256'] != prompt_hashes
                or old['frozen_scorer_sha256'] != sha(PARENT/'experiment.py')):
            raise RuntimeError('Frozen ablation inputs changed; use another version')
    else:
        EXP.save(manifest, {'frozen_utc': datetime.now(timezone.utc).isoformat(),
            'source_sha256': sha(Path(__file__)),
            'frozen_scorer_sha256': sha(PARENT/'experiment.py'),
            'benchmark_sha256': sha(PARENT/'benchmark.jsonl'),
            'parent_manifest_sha256': sha(PARENT/'manifest.json'),
            'prompt_sha256': prompt_hashes, 'arms': ARMS,
            'removed_rule_numbers': {a: sorted(v) for a, v in REMOVALS.items()},
            'tasks': 80, 'semantic_groups': 16, 'repeats_per_arm': 1,
            'temperature': .1, 'model': EXP.php('metadata'),
            'primary': 'strict pass after same unchanged generic validator',
            'secondary': 'raw output, per-category pass, field accuracy, overclarification, false-ready',
            'comparison': 'full method rerun interleaved with all ablation arms',
            'retry': parent['retry_policy'],
            'interpretation': 'follow-up explanatory analysis on an already inspected synthetic benchmark',
            'clarification': 'old fixed-answer results retained separately; no causal ablation claim'})
    EXP.save(OUT/'prompts.json', prompts)
    lines = ['# 消融实验冻结协议', '',
        '沿用原80条任务及16个任务组，不修改标签、原始评分器、基础JSON协议或通用校验器。', '',
        '完整提示与三种消融提示交错调用同一个模型，每任务每臂一次，温度0.1。仅API或传输失败重试一次。', '',
        '| 比较臂 | 删除内容 | 保持内容 |', '|---|---|---|',
        '| 完整方法 | 无 | 九条规则全部保留 |',
        '| 去掉语义口径细则 | 规则2、4、5、6：质量与时间口径、高度区分、预算及软偏好 | 基础字段定义及其他规则 |',
        '| 去掉单位换算细则 | 规则3：秒、克、万元、千米的显式换算 | 基础单位定义及其他规则 |',
        '| 去掉缺失与冲突处理细则 | 规则1、7、8、9：补全限制、互斥处理、完整性和决策顺序、更新规则 | 基础JSON协议已有的一般未知/冲突要求 |',
        '| 去掉通用校验 | 对同期完整方法直接评价原始输出 | 模型输出不重新调用 |', '',
        '主要终点：同一通用校验后严格通过数。并报告原始输出，以识别校验器是否补偿了被移除的规则。', '',
        '配对差异按16个任务组聚类bootstrap，报告完整方法减去消融方法的差及区间。', '',
        '原提示的基础字段定义始终保留；实验删除的是补充提示细则，不能解释为移除了模型本身的语义或换算能力。', '',
        '这是在已查看结果的任务集上的追加解释实验。完整对照同期重跑，用于显示单次采样波动，不将旧64/80视为固定常数。', '',
        '澄清前后额外信息不同，原32条脚本澄清结果单独保留，不作为公平的去模块因果比较。']
    (OUT/'消融实验协议.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    return cases()


def tests():
    prompts = {a: prompt_for(a) for a in ARMS}
    original = EXP.read(PARENT/'prompts.json')['structured']
    assert prompts['full'] == original
    assert len(set(prompts.values())) == 4
    rule_lines = {int(n): text for n, text in re.findall(r'(?m)^(\d+)\. ([^\n]+)', EXP.STRUCTURED_RULES)}
    for a, text in prompts.items():
        assert text.startswith(EXP.CONTRACT)
        for n, line in rule_lines.items():
            assert (f'{n}. {line}' in text) == (n not in REMOVALS[a])
    for c in cases():
        assert EXP.score(c, c['gold'])['passed']
    assert sha(PARENT/'benchmark.jsonl') == EXP.read(PARENT/'manifest.json')['benchmark_sha256']
    print('Passed exact full-prompt equality, isolated rule removal, benchmark hash and scorer invariants.', flush=True)


def run_one(case, arm):
    directory = OUT/'calls'/case['case_id']
    directory.mkdir(parents=True, exist_ok=True)
    messages = [{'role': 'system', 'content': prompt_for(arm)},
                {'role': 'user', 'content': case['text']}]
    record = EXP.call(messages, directory/(arm+'.json'))
    response = record['response']
    obj = EXP.parse(response.get('content')) if response.get('success') else None
    guarded = EXP.gate(obj, [case['text']])
    EXP.save(directory/(arm+'_raw_prediction.json'), obj)
    EXP.save(directory/(arm+'_gated_prediction.json'), guarded)
    return case['case_id'], arm, response.get('success', False)


def run(workers):
    tasks = prepare()
    jobs = [(c, a) for c in tasks for a in ARMS]
    random.Random(2026111602).shuffle(jobs)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_one, c, a) for c, a in jobs]
        for i, future in enumerate(as_completed(futures), 1):
            cid, arm, ok = future.result()
            print(f'ABLATION {i}/{len(jobs)} {cid} {arm} api_ok={ok}', flush=True)
    report()


def extra_questions(tasks, objects):
    total = 0; fields = {}
    for c, obj in zip(tasks, objects):
        if not EXP.shape_valid(obj):
            continue
        extra = set(obj['clarify_fields']) - set(c['gold']['clarify_fields'])
        total += bool(extra)
        for k in extra: fields[k] = fields.get(k, 0) + 1
    return {'tasks': total, 'fields': fields}


def report():
    tasks = prepare(); results = {}; outputs = {}
    for arm in ARMS:
        results[arm] = {}; outputs[arm] = {}
        for kind in ['raw', 'gated']:
            objects = []; rows = []
            for c in tasks:
                path = OUT/'calls'/c['case_id']/(arm+'_'+kind+'_prediction.json')
                obj = EXP.read(path) if path.exists() else None
                objects.append(obj); rows.append(EXP.score(c, obj))
            outputs[arm][kind] = objects
            results[arm][kind] = {'overall': EXP.summary(rows), 'cases': rows,
                'by_category': {cat: EXP.summary([r for r in rows if r['category'] == cat]) for cat in EXP.CATEGORIES},
                'unnecessary_clarification': extra_questions(tasks, objects)}
    primary = results['full']['gated']['cases']
    results['paired_full_minus_ablation'] = {
        a: EXP.cluster_difference(results[a]['gated']['cases'], primary)
        for a in ARMS if a != 'full'}
    results['validator_effect'] = EXP.cluster_difference(results['full']['raw']['cases'], primary)
    parent = EXP.read(PARENT/'results.json')
    results['repeat_check'] = {
        'old_full_gated': parent['structured_gated']['overall']['strict_pass'],
        'new_full_gated': results['full']['gated']['overall']['strict_pass'],
        'new_minus_old': EXP.cluster_difference(parent['structured_gated']['cases'], primary),
        'interpretation': 'two independent draws per task of the identical full prompt; do not pool as extra tasks'}
    records = []
    for c in tasks:
        for arm in ARMS:
            path = OUT/'calls'/c['case_id']/(arm+'.json')
            if path.exists(): records.extend(EXP.read(path)['attempts'])
    good = [r for r in records if r.get('success')]
    def counts(key):
        out = {}
        for r in good: out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
        return out
    results['api'] = {'requests': len(records), 'successful': len(good),
        'models_returned': counts('model_returned'), 'fingerprints': counts('system_fingerprint'),
        'prompt_tokens': sum((r.get('usage') or {}).get('prompt_tokens', 0) for r in records),
        'completion_tokens': sum((r.get('usage') or {}).get('completion_tokens', 0) for r in records)}
    results['annotation_status'] = 'synthetic_author_annotation_not_expert_reviewed'
    EXP.save(OUT/'results.json', results)
    with (OUT/'消融逐条评分.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['arm','output','case_id','category','strict_pass','correct_fields','expected_fields','decision_correct','extra_questions','wrong_or_missing_fields'])
        for arm in ARMS:
            for kind in ['raw','gated']:
                for c, obj, row in zip(tasks, outputs[arm][kind], results[arm][kind]['cases']):
                    q = sorted(set(obj['clarify_fields']) - set(c['gold']['clarify_fields'])) if EXP.shape_valid(obj) else []
                    w.writerow([arm,kind,row['case_id'],row['category'],row['passed'],row['correct'],row['expected'],row['decision_correct'],','.join(q),','.join(row['wrong_fields']+row['missing_fields'])])
    write_report(tasks, results, parent)
    plot(results)
    print(json.dumps({'primary': {a: results[a]['gated']['overall'] for a in ARMS},
        'paired': results['paired_full_minus_ablation'], 'repeat': results['repeat_check'],
        'api': results['api']}, ensure_ascii=False), flush=True)


def write_report(tasks, data, parent):
    def pct(v): return '—' if v is None else f'{v:.1%}'
    full = data['full']['gated']['overall']
    lines = ['# 自然语言到工程约束：消融实验报告', '',
        '## 设计', '',
        '沿用已冻结的80条合成需求及16个任务组。完整提示与三种删除规则后的提示交错调用同一模型，每任务每臂一次，温度0.1。基础字段、JSON协议、参考标签、评分器和通用校验器不变。完整提示与上一轮逐字相同，本轮重新调用作为同期对照。', '',
        '| 消融 | 删除内容 |', '|---|---|',
        '| 去掉语义口径细则 | 质量与时间口径、高度区分、预算范围及软偏好处理 |',
        '| 去掉单位换算细则 | 秒、克、万元、千米的显式换算公式 |',
        '| 去掉缺失与冲突处理细则 | 不擅自补全、互斥字段处理、完整性与决策顺序、更新规则 |',
        '| 去掉通用校验 | 同期完整提示的原始输出直接评分，无需额外模型调用 |', '',
        '移除的是补充提示细则。基础字段定义和一般的未知/冲突处理要求仍保留，模型自身能力不被移除。', '',
        '## 主要结果：采用相同通用校验器', '',
        '| 方法 | 严格通过 | 相对完整方法变化 | 字段准确率 | 不必要澄清任务数 | 错误放行 |',
        '|---|---:|---:|---:|---:|---:|']
    for arm in ARMS:
        s = data[arm]['gated']['overall']; excess = data[arm]['gated']['unnecessary_clarification']['tasks']
        delta = s['strict_pass'] - full['strict_pass']
        lines.append(f"| {LABELS[arm]} | {s['strict_pass']}/80（{pct(s['strict_rate'])}） | {delta:+d}条 | {pct(s['field_accuracy'])} | {excess}/80 | {s['false_ready']}/48 |")
    lines += ['', '## 原始输出与校验后对比', '',
        '| 方法 | 原始严格通过 | 校验后严格通过 | 校验带来的变化 |', '|---|---:|---:|---:|']
    for arm in ARMS:
        a=data[arm]['raw']['overall']['strict_pass']; b=data[arm]['gated']['overall']['strict_pass']
        lines.append(f'| {LABELS[arm]} | {a}/80 | {b}/80 | {b-a:+d}条 |')
    lines += ['', '## 分类别结果：校验后', '',
        '| 类别 | 完整方法 | 去语义口径 | 去单位细则 | 去缺失/冲突细则 |', '|---|---:|---:|---:|---:|']
    for cat, label in zip(EXP.CATEGORIES,['明确表达','等义改写','参数缺失','语义歧义','条件冲突']):
        lines.append('| '+label+' | '+' | '.join(str(data[a]['gated']['by_category'][cat]['strict_pass'])+'/16' for a in ARMS)+' |')
    lines += ['', '## 配对差异', '',
        '以下差值为“完整方法−消融方法”，正值表示完整方法通过率更高。区间按16个任务组进行聚类bootstrap。', '']
    for arm, s in data['paired_full_minus_ablation'].items():
        lo,hi=s['ci95_group_bootstrap']
        lines.append(f"- {LABELS[arm]}：{s['difference']*100:+.2f}个百分点，95%区间[{lo*100:+.2f}, {hi*100:+.2f}]个百分点。")
    lines += ['', '## 同期完整对照与上一轮重复', '',
        f"同一完整提示上一轮严格通过{data['repeat_check']['old_full_gated']}/80，本轮{data['repeat_check']['new_full_gated']}/80。每条任务只有两次完整提示采样，单轮差异体现采样波动。消融主结论使用同期对照，不把旧64/80视为固定性能。", '',
        '## 解释', '']
    for arm in ARMS[1:]:
        s=data['paired_full_minus_ablation'][arm];lo,hi=s['ci95_group_bootstrap']
        if lo <= 0 <= hi:
            interpretation='区间包含0，本轮尚不能确认该规则块具有稳定的正向贡献。'
        elif lo > 0:
            interpretation='本轮配对结果支持保留该规则块；仍需独立任务及重复采样复核。'
        else:
            interpretation='本轮删除该规则块后的表现更好，应结合不必要澄清和类别结果检查规则副作用。'
        lines.append(f'- {LABELS[arm]}：{interpretation}')
    raw=data['full']['raw']['overall']['strict_pass'];gated=full['strict_pass']
    lines.append(f'- 通用校验：本轮将完整提示从{raw}/80改变为{gated}/80；类型和完整性校验的作用应按此实际变化报告。')
    for arm in ARMS:
        q=data[arm]['gated']['unnecessary_clarification']
        lines.append(f"- {LABELS[arm]}不必要澄清字段分布：`{json.dumps(q['fields'],ensure_ascii=False)}`。")
    clar=parent['clarification']
    lines += ['', '## 澄清实验单独保留', '',
        f"上一轮固定回答脚本在32条缺失/歧义任务中恢复{clar['after']['strict_pass']}/32。澄清前后可获得的信息不同，因此该结果不列为与本次提示规则消融等价的因果比较。", '',
        '## 可用于论文的写法', '',
        '为分析任务规范中不同规则块的作用，设计语义口径细则、单位换算细则及缺失与冲突处理细则的逐项消融，并以完整方法原始输出与校验后输出比较通用校验器的贡献。所有消融保留相同基础字段和输出协议，采用同一模型、温度、任务集与评分器。完整方法在消融运行期间重新采样，按任务组聚类估计完整方法与消融版本的配对差异。', '',
        '## 数据与复现', '',
        '本次为原合成任务集上的追加解释实验，每臂单次采样，标注尚未经专家复核。模块之间存在交互，效果不能简单相加。', '',
        '所有模型请求、响应、提示快照和逐条评分均保存在ablation目录。原生产解析器、原80条任务、原272次调用记录保持不变。', '',
        f"本次API调用{data['api']['requests']}次，成功{data['api']['successful']}次；响应模型统计`{json.dumps(data['api']['models_returned'],ensure_ascii=False)}`，指纹统计`{json.dumps(data['api']['fingerprints'],ensure_ascii=False)}`。", '',
        '离线重算：`python ablation_experiment.py report`。完整交付中的离线复核脚本禁止发起API调用。']
    (OUT/'消融实验报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def plot(data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams['font.sans-serif']=['Microsoft YaHei','SimHei'];plt.rcParams['axes.unicode_minus']=False
    fig,axs=plt.subplots(1,3,figsize=(15.5,5))
    labels=['完整','去语义口径','去单位细则','去缺失/冲突']
    heights=[data[a]['gated']['overall']['strict_pass'] for a in ARMS]
    bars=axs[0].bar(range(4),heights,color=['#126b79','#df9c55','#e9bd80','#8b9bb0'])
    axs[0].set_xticks(range(4),labels,rotation=25,ha='right');axs[0].set_ylim(0,90)
    axs[0].set_title('(a) 同期消融：相同校验器');axs[0].set_ylabel('严格通过任务数 / 80')
    for bar in bars:axs[0].text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,str(int(bar.get_height())),ha='center')
    matrix=np.array([[data[a]['gated']['by_category'][c]['strict_pass'] for c in EXP.CATEGORIES] for a in ARMS])
    axs[1].imshow(matrix,cmap='Blues',vmin=0,vmax=16,aspect='auto')
    axs[1].set_yticks(range(4),labels);axs[1].set_xticks(range(5),['明确','改写','缺失','歧义','冲突'])
    axs[1].set_title('(b) 各类别通过数 / 16')
    for i in range(4):
        for j in range(5):axs[1].text(j,i,str(matrix[i,j]),ha='center',va='center',color='white' if matrix[i,j]>10 else '#1b2833')
    x=np.arange(4)
    for i,kind in enumerate(['raw','gated']):
        vals=[data[a][kind]['overall']['strict_pass'] for a in ARMS]
        axs[2].bar(x+(i-.5)*.34,vals,.34,label=['原始输出','通用校验后'][i],color=['#b9c7d4','#126b79'][i])
    axs[2].set_xticks(x,labels,rotation=25,ha='right');axs[2].set_ylim(0,90)
    axs[2].set_title('(c) 通用校验的作用');axs[2].set_ylabel('严格通过任务数 / 80');axs[2].legend(fontsize=9)
    fig.text(.5,.015,'原80条合成任务；16任务组；完整对照同期重跑；各臂单次采样。',ha='center',fontsize=10,color='#555555')
    fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'消融结果图.png',dpi=190);fig.savefig(OUT/'消融结果图.svg');plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['test','prepare','run','report'])
    parser.add_argument('--workers',type=int,default=6);args=parser.parse_args()
    if args.command=='test':tests()
    elif args.command=='prepare':prepare();print('Frozen ablation protocol.',flush=True)
    elif args.command=='run':run(args.workers)
    else:report()
