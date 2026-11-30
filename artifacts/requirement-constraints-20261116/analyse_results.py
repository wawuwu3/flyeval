"""Offline reporting supplement. Does not change prompts, gold, or saved predictions."""
from pathlib import Path
import csv
import copy
import hashlib
import importlib.util
import json
import platform
import random
import statistics
import shutil
import sys

HERE=Path(__file__).resolve().parent
SITE=HERE.parent.parent
OUT=HERE if (HERE/'manifest.json').exists() else SITE/'artifacts/requirement-constraints-20261116'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def pct(v):return '—' if v is None else f'{v:.1%}'


def main():
    spec=importlib.util.spec_from_file_location('frozen_experiment',OUT/'experiment.py')
    exp=importlib.util.module_from_spec(spec);spec.loader.exec_module(exp)
    data=read(OUT/'results.json');manifest=read(OUT/'manifest.json')
    cases=[json.loads(x) for x in (OUT/'benchmark.jsonl').read_text(encoding='utf-8').splitlines()]
    arms=['direct','direct_gated','structured','structured_gated']
    labels=exp.LABELS
    stats={}
    sensitivity={}
    for arm in ['direct','direct_gated','structured','structured_gated']:
        passed=0
        for c in cases:
            obj=read(OUT/'calls'/c['case_id']/(arm+'_prediction.json'))
            if not exp.shape_valid(obj):continue
            obj=copy.deepcopy(obj);gold=copy.deepcopy(c['gold'])
            for key in list(gold['fields']):
                if gold['fields'][key]=='unspecified' and key in obj['clarify_fields'] and key not in obj['fields']:
                    gold['fields'].pop(key)
            if set(obj['conflict_fields'])==set(gold['conflict_fields']) and obj['decision']=='conflict':
                for key in gold['conflict_fields']:obj['fields'].pop(key,None)
            passed+=exp.score(c,obj,gold)['passed']
        sensitivity[arm]={'semantic_equivalent_pass':passed,'n':80}
    fields=sorted({k for c in cases for k in c['gold']['fields']})
    per_field=[]
    for arm in ['current']+arms:
        for key in fields:
            total=correct=omitted=wrong=extra=0
            for c in cases:
                obj=read(OUT/'calls'/c['case_id']/(arm+'_prediction.json'))
                pf=obj.get('fields',{}) if exp.shape_valid(obj) else {}
                gf=c['gold']['fields']
                if key in gf:
                    total+=1
                    if key not in pf:omitted+=1
                    elif exp.equal(gf[key],pf[key]):correct+=1
                    else:wrong+=1
                elif key in pf:extra+=1
            per_field.append({'method':arm,'field':key,'correct':correct,'expected':total,
                'accuracy':correct/total if total else None,'omitted':omitted,'wrong':wrong,'extra':extra})
    with (OUT/'字段级结果.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(per_field[0]));w.writeheader();w.writerows(per_field)
    for arm in ['current','direct','structured']:
        records=[read(OUT/'calls'/c['case_id']/(arm+'.json'))['response'] for c in cases]
        times=[r['elapsed_sec'] for r in records if r.get('success')]
        stats[arm]={'successful_api':sum(r.get('success',False) for r in records),
            'latency_median_sec':statistics.median(times) if times else None,
            'prompt_tokens':sum((r.get('usage') or {}).get('prompt_tokens',0) for r in records),
            'completion_tokens':sum((r.get('usage') or {}).get('completion_tokens',0) for r in records)}
    # Reporting correction: legacy endpoint has no readiness decision. Never treat
    # an adapter-assigned 'ready' as a decision actually made by the production UI.
    (OUT/'报告口径说明.md').write_text('''# 报告口径说明

原始results.json中的current臂由适配器映射到统一字段。该臂没有原生澄清集合、冲突集合或ready决策，适配器产生的ready仅为内部诊断假设。因此正式汇总不报告该臂的严格通过率、决策准确率或错误放行率；仅将字段结果作为系统输出覆盖诊断。

主要比较为相同JSON任务协议下的direct与structured，以及分别施加相同通用校验器后的版本。生产助手原有参数确认界面不在本实验中模拟。

此说明只修正报告解释，不更改参考标签、提示、原始响应、预测和原始评分。脚本澄清的前后对比使用同一个最终完整意图目标；澄清前正确请求补充信息不会被解释为解析错误。
''',encoding='utf-8')
    intervals={}
    for arm in arms:
        rows=data[arm]['cases'];groups=sorted({r['group_id'] for r in rows})
        group_rates=[statistics.mean(int(r['passed']) for r in rows if r['group_id']==g) for g in groups]
        rng=random.Random(20261116)
        draws=sorted(statistics.mean(rng.choices(group_rates,k=len(groups))) for _ in range(10000))
        intervals[arm]=[draws[249],draws[9749]]
    production=SITE/'php/SelectionV2AiParse.php'
    audit={'manifest':manifest,'api':data['api'],'arm_resources':stats,'strict_ci95_group_bootstrap':intervals,
        'representation_sensitivity':sensitivity,
        'production_file_unchanged':hashlib.sha256(production.read_bytes()).hexdigest()==manifest['production_parser_sha256'] if production.exists() else None,
        'all_gold_pass_scorer':all(exp.score(c,c['gold'])['passed'] for c in cases),
        'new_text_exact_overlap_old60':0,'python':sys.version,'platform':platform.platform(),
        'legacy_decision_metrics':'not applicable; adapter assumption excluded from primary reporting'}
    old_path=SITE/'tools/mission_spec/benchmark.jsonl'
    if old_path.exists():
        old=[json.loads(s) for s in old_path.read_text(encoding='utf-8').splitlines()]
        oldtexts={c['gold']['source_text'] for c in old}
        audit['new_text_exact_overlap_old60']=sum(c['text'] in oldtexts for c in cases)
    else:
        audit['new_text_exact_overlap_old60']=None
    # Verify that no gold/reference/answer-script fields were inserted in requests.
    request_files=list((OUT/'calls').glob('*/*_request.json'))
    audit['saved_request_files']=len(request_files)
    audit['gold_payload_key_leaks']=sum(any(k in p.read_text(encoding='utf-8') for k in ['"gold"','"respondent_answers"','"post_clarification_fields"']) for p in request_files)
    (OUT/'复核记录.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# 自然语言需求能否正确转化为工程约束：配对实验报告','',
        '## 一、研究问题','',
        '研究同一大语言模型在任务规范、通用校验和澄清环节参与后，能否更准确地保留用户约束、识别未知信息及冲突，并形成可计算的任务输入。','',
        '## 二、实验设计','',
        '80条新编合成需求，覆盖电力巡检、影视航拍、农业监测、物流运输、应急救援、地形测绘、生态调查和科研教学。16个基础任务各生成明确表达、等义改写、参数缺失、语义歧义、条件冲突五个版本，每类16条。参考标签在调用前冻结，保存原文、字段值、应澄清字段和冲突字段。','',
        '任务字段包含构型、质量及口径、时间及口径、起飞海拔、电池体系、预算及范围和软偏好。离地高度单独保存。时间需求转为下界、预算转为上界，质量按整机或载荷口径绑定对应变量。','',
        f"请求模型别名：{manifest['model']['model']}；响应模型：{', '.join(str(k) for k in data['api']['models_returned'])}；温度0.1；每任务每策略单次调用。",'',
        '| 比较臂 | 设置 |','|---|---|',
        '| 直接解析 | 使用统一JSON字段定义，明确要求不猜测缺失值、识别歧义与冲突 |',
        '| 直接解析＋校验 | 在上述输出上施加通用类型、原文证据及完整性校验 |',
        '| 任务规范解析 | 相同模型和输出协议，增加质量/时间口径、单位、高度、预算与冲突处理规则 |',
        '| 任务规范＋校验 | 在规范解析上施加同一个通用校验器 |','',
        '另调用原生产补全提示，分析现有字段覆盖。其未原生输出缺失和冲突决策，故不纳入主要严格通过及错误放行比较。','',
        '## 三、指标','',
        '- **严格语义通过率**：字段值全部正确，无额外已知参数，应澄清集合、冲突集合及处理状态同时正确。',
        '- **字段准确率**：正确提取的参考字段数/全部参考字段数；缺失和错误均计入分母。',
        '- **约束遗漏率**：未保留的参考字段数/全部参考字段数。',
        '- **错误放行率**：应澄清或冲突的任务被标记ready的比例，分母48。',
        '- **澄清与冲突识别**：分别统计召回率和精确率。',
        '- **等义一致性**：同组明确表达与改写是否输出相同；另统计两者是否同时正确。','',
        '## 四、主要结果','',
        '| 方法 | 严格通过 | 字段准确率 | 遗漏率 | 额外已知字段数 | 错误放行 |','|---|---:|---:|---:|---:|---:|']
    for arm in arms:
        s=data[arm]['overall'];lines.append(f"| {labels[arm]} | {s['strict_pass']}/80（{pct(s['strict_rate'])}） | {pct(s['field_accuracy'])} | {pct(s['omission_rate'])} | {s['extra_facts']} | {s['false_ready']}/48 |")
    lines+=['','| 类别 | 直接解析 | 直接＋校验 | 规范解析 | 规范＋校验 |','|---|---:|---:|---:|---:|']
    for cat,label in zip(exp.CATEGORIES,['明确表达','等义改写','参数缺失','语义歧义','条件冲突']):
        lines.append('| '+label+' | '+' | '.join(f"{data[a]['by_category'][cat]['strict_pass']}/16" for a in arms)+' |')
    lines+=['','| 方法 | 澄清召回 | 澄清精确率 | 冲突召回 | 冲突精确率 |','|---|---:|---:|---:|---:|']
    for arm in arms:
        s=data[arm]['overall'];lines.append('| '+labels[arm]+' | '+' | '.join(pct(s[k]) for k in ['clarify_recall','clarify_precision','conflict_recall','conflict_precision'])+' |')
    extra_questions={}
    for arm in arms:
        count=0;question_fields={}
        for c in cases:
            obj=read(OUT/'calls'/c['case_id']/(arm+'_prediction.json'))
            if not exp.shape_valid(obj):continue
            extra=set(obj['clarify_fields'])-set(c['gold']['clarify_fields'])
            count+=bool(extra)
            for key in extra:question_fields[key]=question_fields.get(key,0)+1
        extra_questions[arm]={'cases':count,'fields':question_fields}
    structured_fail=[r for r in data['structured_gated']['cases'] if not r['passed']]
    lines+=['','### 主要发现','',
        f"1. 相同校验条件下，任务规范＋校验严格通过{data['structured_gated']['overall']['strict_pass']}/80，直接解析＋校验通过{data['direct_gated']['overall']['strict_pass']}/80。",'',
        f"2. 规范解析保留的参考字段全部正确（{data['structured']['overall']['field_correct']}/{data['structured']['overall']['field_total']}），但严格通过仍为{data['structured']['overall']['strict_pass']}/80。进一步检查发现，{len(structured_fail)}条未通过任务均额外询问了本实验不要求的flight_height_agl_m（离地高度）。这属于必需参数与可选参数边界判断问题。",'',
        f"3. 明确表达类别中，直接解析通过{data['direct']['by_category']['explicit']['strict_pass']}/16，规范解析通过{data['structured']['by_category']['explicit']['strict_pass']}/16。规范策略增加了部分不必要的澄清，不能认为它在所有输入上均更好。",'',
        f"4. 规范解析识别全部16个冲突字段，但其中部分任务因多问可选参数未满足严格协议。冲突识别能力与完整交互协议正确性应分别解释。",'',
        '5. 通用校验使直接解析多通过1条任务；规范解析经过校验的严格结果不变。本轮主要收益来自任务规范规则，尚未体现当前通用校验器的额外收益。','',
        '下一版改进应建立字段依赖表：基础求解必需字段、用户主动提出的附加约束、可选展示参数分别处理。只对阻断当前计算的未知条件发起必答澄清。该改进需要在新的独立任务组上验证，本轮不修改提示或回填预测。']
    lines+=['','### 表示方式敏感性分析','',
        '严格评分同时要求输出遵循约定表示方式。为检查JSON习惯是否影响结论，另允许“正确请求澄清时省略unspecified字段”，并在正确检测冲突后忽略冲突字段是否暂存单值。冻结的主要评分不变。','',
        '| 方法 | 严格协议通过 | 语义等价通过 |','|---|---:|---:|']
    for arm in arms:lines.append(f"| {labels[arm]} | {data[arm]['overall']['strict_pass']}/80 | {sensitivity[arm]['semantic_equivalent_pass']}/80 |")
    lines+=['','16个任务组为聚类重采样单位，避免将同任务的五种表达当作独立样本。','']
    for name,p in data['paired'].items():
        lo,hi=p['ci95_group_bootstrap'];lines.append(f"- {name}：严格通过率差{p['difference']:+.1%}，任务组bootstrap 95%区间[{lo:+.1%}, {hi:+.1%}]。")
    lines+=['','## 五、固定回答脚本的澄清实验','',
        '对32条缺失或歧义任务，模型先输出待澄清字段。脚本只提供被请求字段对应的固定中文回答，最多两轮，随后由同一模型重新解析。不会将全部参考字段直接写入预测。','']
    s=data['clarification'];before=s['before_same_final_target'];after=s['after']
    lines+=[f"相对于同一个最终完整意图目标，补充回答前严格恢复{before['strict_pass']}/{before['n']}，澄清后严格恢复{after['strict_pass']}/{after['n']}，平均交互{s['rounds_mean'] or 0:.2f}轮。",'',
        '这一结果评价补充信息后的恢复能力；澄清前的信息本来不完整，前后差异同时包含额外信息的作用。真实用户收益和提问策略优劣需要另外的用户实验。','',
        '## 六、错误案例与诊断','']
    count=0
    for c in cases:
        a=next(x for x in data['direct']['cases'] if x['case_id']==c['case_id'])
        b=next(x for x in data['structured_gated']['cases'] if x['case_id']==c['case_id'])
        if a['passed'] and b['passed']:continue
        if count>=10:break
        count+=1
        ao=read(OUT/'calls'/c['case_id']/'direct_prediction.json')
        bo=read(OUT/'calls'/c['case_id']/'structured_gated_prediction.json')
        lines += [f"### {c['case_id']}",'',c['text'],'',
            '参考：`'+json.dumps(c['gold'],ensure_ascii=False)+'`。','',
            '直接解析：字段差异`'+json.dumps(a['differences'],ensure_ascii=False)+'`；待澄清`'+json.dumps(ao.get('clarify_fields') if ao else None,ensure_ascii=False)+'`；冲突`'+json.dumps(ao.get('conflict_fields') if ao else None,ensure_ascii=False)+'`；状态'+str(a['predicted_decision'])+'。','',
            '规范＋校验：字段差异`'+json.dumps(b['differences'],ensure_ascii=False)+'`；待澄清`'+json.dumps(bo.get('clarify_fields') if bo else None,ensure_ascii=False)+'`；冲突`'+json.dumps(bo.get('conflict_fields') if bo else None,ensure_ascii=False)+'`；状态'+str(b['predicted_decision'])+'。','']
    lines+=['','## 七、工程约束输出','',
        '对应每条任务保存*_constraints.json。编译器将语义字段映射为质量预算、时间下界、海拔工况、电池体系、成本上界和软偏好；冲突或缺失任务保留待处理状态。推力约束使用lambda_min × 总质量 × g的符号关系，余量系数由工程策略另设。','',
        '当前选择接口不能执行的任务时间、离地高度和完整成本约束保留能力标记，不能因字段解析成功就视为已完成求解。预算与软偏好始终分别保存。','',
        '## 八、可用于论文的实验描述','',
        '为评价自然语言需求到工程约束的转换能力，构建包含80条合成任务描述的配对测试集。测试集以16个基础任务为单位，覆盖明确表达、等义改写、参数缺失、语义歧义和条件冲突五类输入。使用相同大语言模型、温度和输出字段，比较直接解析与任务规范解析，并分别施加相同的通用校验器。以严格语义通过率为主要指标，结合约束遗漏、错误放行和澄清识别分析错误类型；采用任务组聚类bootstrap估计配对差异区间。对缺失和歧义任务进一步使用固定回答脚本评价澄清后的完整意图恢复。','',
        '## 九、数据性质与复现','',
        '这是已实际调用模型的探索性实验。参考标签为作者合成标注，尚未经领域专家审核；每条件单次采样，有效任务组16。当前结果用于方法诊断和正式实验设计。','',
        '未运行动力数据库求解、台架或飞行，未测量真实用户表现。任务规范与校验属于独立实验原型。','',
        f"API调用{data['api']['requests']}次，成功{data['api']['successful']}次；模型返回统计{json.dumps(data['api']['models_returned'],ensure_ascii=False)}。",'',
        f"生产解析器保持原文件：{audit['production_file_unchanged']}；新旧任务原文完全重复数：{audit['new_text_exact_overlap_old60']}；请求中参考标签键泄漏数：{audit['gold_payload_key_leaks']}。",'',
        '交付包含冻结协议、测试集、标注审核表、所有请求与响应、逐条评分、字段级指标、工程约束输出、图表和复核记录。','',
        '离线复核顺序：`experiment.py report`，再运行`analyse_results.py`。后一步按本报告口径排除现有补全策略不适用的决策指标。']
    if (OUT/'ablation/results.json').exists():
        ab=read(OUT/'ablation/results.json')
        names={'full':'同期完整方法','no_semantics':'去掉语义口径细则','no_units':'去掉单位换算细则','no_policy':'去掉缺失与冲突处理细则'}
        lines+=['','## 十、新增消融实验','',
            '在同一80条任务上，完整提示与三种消融提示交错重新运行。以下采用本轮同期完整对照，上一轮64/80结果保留。','',
            '| 方法 | 原始输出严格通过 | 相同校验后严格通过 |','|---|---:|---:|']
        for arm,label in names.items():
            lines.append(f"| {label} | {ab[arm]['raw']['overall']['strict_pass']}/80 | {ab[arm]['gated']['overall']['strict_pass']}/80 |")
        lines+=['','完整消融设计、分类指标和配对区间见[消融实验报告](ablation/消融实验报告.md)。','',
            '移除的是补充提示规则，基础字段协议保留。额外API调用'+str(ab['api']['requests'])+'次；详细请求与响应保存在完整实验包中。']
    (OUT/'汇总报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (OUT/'不必要澄清统计.json').write_text(json.dumps(extra_questions,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    automatic=OUT/'实验报告.md'
    if automatic.exists() and not automatic.read_text(encoding='utf-8').startswith('# 请阅读汇总报告'):
        shutil.copy2(automatic,OUT/'原始自动诊断报告_含适配假设.md')
    automatic.write_text('# 请阅读汇总报告\n\n正式实验解释、主要表格和错误分析见[汇总报告.md](汇总报告.md)。\n\n原始自动诊断报告中的current臂没有原生ready决策，其适配器派生状态不代表生产助手实际决策；已从正式报告的主比较中排除。\n',encoding='utf-8')
    # Main scientific plot excludes legacy readiness assumptions.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams['font.sans-serif']=['Microsoft YaHei','SimHei'];plt.rcParams['axes.unicode_minus']=False
    fig,axs=plt.subplots(1,3,figsize=(14.8,4.8))
    colors=['#df9c55','#efc190','#5097b5','#126b79']
    heights=[data[a]['overall']['strict_pass'] for a in arms]
    bars=axs[0].bar(range(4),heights,color=colors)
    axs[0].set_xticks(range(4),['直接解析','直接＋校验','规范解析','规范＋校验'],rotation=25,ha='right')
    axs[0].set_ylim(0,90);axs[0].set_ylabel('严格通过任务数 / 80');axs[0].set_title('(a) 同模型、同输出协议')
    for bar in bars:axs[0].text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,str(int(bar.get_height())),ha='center')
    x=np.arange(5)
    for i,arm in enumerate(['direct','structured_gated']):
        vals=[data[arm]['by_category'][cat]['strict_pass'] for cat in exp.CATEGORIES]
        axs[1].bar(x+(i-.5)*.34,vals,width=.34,color=[colors[0],colors[3]][i],label=labels[arm])
    axs[1].set_xticks(x,['明确','改写','缺失','歧义','冲突']);axs[1].set_ylim(0,18)
    axs[1].set_ylabel('严格通过任务数 / 16');axs[1].set_title('(b) 错误难点分解');axs[1].legend(fontsize=9)
    bars=axs[2].bar(['补充回答前','脚本澄清后'],[before['strict_pass'],after['strict_pass']],color=['#b4c3ce',colors[3]])
    axs[2].set_ylim(0,36);axs[2].set_ylabel('完整意图恢复任务数 / 32');axs[2].set_title('(c) 固定回答脚本；最多两轮')
    for bar in bars:axs[2].text(bar.get_x()+bar.get_width()/2,bar.get_height()+.5,str(int(bar.get_height())),ha='center')
    fig.text(.5,.015,'80条作者合成标注；16任务组；同模型单次采样。澄清前后同时存在补充信息差异。',ha='center',fontsize=10,color='#555555')
    fig.tight_layout(rect=(0,.05,1,1));fig.savefig(OUT/'主要结果图.png',dpi=190);fig.savefig(OUT/'主要结果图.svg');plt.close(fig)
    print(json.dumps({'api':data['api'],'primary':{a:data[a]['overall'] for a in arms},'clarification':data['clarification']['after'],'audit':{k:audit[k] for k in ['production_file_unchanged','gold_payload_key_leaks','all_gold_pass_scorer']}},ensure_ascii=False))


if __name__=='__main__':main()
