"""Offline analysis and Chinese chart/report delivery. No API or database calls."""
import csv, hashlib, json, math, re, shutil, statistics, sys, zipfile
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import experiment as e

OUT=e.OUT
DELIVERY=e.SITE.parent/'output/experiments/需求到选型端到端实验_20261116'
ARMS=['rule','llm','rule_confirm','llm_confirm']
LABEL={'rule':'规则解析','llm':'大模型解析','rule_confirm':'规则＋澄清','llm_confirm':'大模型＋澄清'}
VAR={'explicit':'完整需求','missing':'缺失需求','ambiguous':'歧义需求'}
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','axes.facecolor':'white','savefig.facecolor':'white'})
COLORS=['#8996a5','#557d9c','#49a698','#1e6675']

def write_csv(name,rows):
    if not rows:return
    with (DELIVERY/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
def rate(n,d):return f'{n}/{d}（{n/d*100:.1f}%）' if d else '0/0'
def ci(rows,a,b,metric='pass_true'):
    ids=sorted({x['group_id'] for x in rows});v=[]
    for gid in ids:
        av=[int(x[metric]) for x in rows if x['group_id']==gid and x['arm']==a]
        bv=[int(x[metric]) for x in rows if x['group_id']==gid and x['arm']==b]
        v.append(np.mean(bv)-np.mean(av))
    rng=np.random.default_rng(20261116)
    z=np.mean(np.asarray(v)[rng.integers(0,len(v),size=(10000,len(v)))],axis=1)*100
    return {'difference_pp':float(np.mean(v)*100),'ci95_pp':[float(np.percentile(z,2.5)),float(np.percentile(z,97.5))]}
def fmtci(x):return f'{x["difference_pp"]:+.1f} 个百分点［{x["ci95_pp"][0]:+.1f}, {x["ci95_pp"][1]:+.1f}］'
def savefig(fig,name):
    fig.savefig(DELIVERY/name,dpi=180,bbox_inches='tight');plt.close(fig)
def reason(row,gold):
    if not row['returned']:return '无配置／未派发'
    f=row['true_forward']
    if not f['success']:return '性能计算失败'
    if not f['frame_ok'] or not f['battery_ok']:return '构型或电池不符'
    if f['hover_min'] is None or f['hover_min']+1e-9<gold['endurance_min']:return '续航不足'
    if f['warnings']:return '触发安全告警'
    return '复评达标'
def cfg(c):
    if not c:return ['无配置','-','-','-','-']
    return [c['motor']['brand']+' '+c['motor']['model'],c['propeller']['model'],c['esc']['model'],c['battery']['label'],str(c['aircraft']['frame_mm'])+' mm']
def analyse():
    DELIVERY.mkdir(parents=True,exist_ok=True)
    cases=e.read(OUT/'cases.json');byid={c['case_id']:c for c in cases}
    rows=sum([e.read(p) for p in sorted((OUT/'outcomes').glob('*.json'))],[])
    assert len(rows)==240,'Run must complete all 60 cases x 4 arms'
    refs=[e.read(p) for p in sorted((OUT/'references').glob('*.json'))]
    assert len(refs)==20
    summary=[]
    for arm in ARMS:
        rr=[x for x in rows if x['arm']==arm]
        summary.append({'arm':arm,'label':LABEL[arm],'n':len(rr),'input_correct':sum(x['input_correct'] for x in rr),
            'returned':sum(x['returned'] for x in rr),'pass_true':sum(x['pass_true'] for x in rr),'self_only':sum(x['self_only'] for x in rr),
            'joint_correct_and_pass':sum(x['input_correct'] and x['pass_true'] for x in rr),
            'wrong_input_but_pass':sum(not x['input_correct'] and x['pass_true'] for x in rr),
            'mean_questions':statistics.mean(x['questions'] for x in rr),'mean_rounds':statistics.mean(x['rounds'] for x in rr)})
    effects={a:ci(rows,a,a+'_confirm') for a in ['rule','llm']}
    input_effects={a:ci(rows,a,a+'_confirm','input_correct') for a in ['rule','llm']}
    transitions={}
    for a in ['rule','llm']:
        index={r['case_id']:r for r in rows if r['arm']==a};paired=[(index[r['case_id']],r) for r in rows if r['arm']==a+'_confirm']
        transitions[a]={'rescued':sum(not x['pass_true'] and y['pass_true'] for x,y in paired),
            'lost':sum(x['pass_true'] and not y['pass_true'] for x,y in paired),
            'corrected_inputs':sum(not x['input_correct'] and y['input_correct'] for x,y in paired)}
    variants=[]
    for v in VAR:
        for a in ARMS:
            rr=[x for x in rows if x['variant']==v and x['arm']==a]
            variants.append(dict(variant=v,arm=a,n=len(rr),input_correct=sum(x['input_correct'] for x in rr),pass_true=sum(x['pass_true'] for x in rr)))
    mechanisms=[];ranking=[]
    for ref in refs:
        pool=ref['pool'];uid=sorted(pool,key=lambda x:x['candidate']['uid'])
        gate=lambda x:x['candidate']['full_match'] and x['candidate']['endurance_ratio']>=1
        strictuid=[x for x in uid if gate(x)];strictranked=[x for x in pool if gate(x)]
        valid=[x for x in pool if x['forward']['pass_true']]
        scanned=next((i+1 for i,x in enumerate(pool) if x['forward']['pass_true']),len(pool))
        choices={'原V2 Top1':pool[:1],'固定UID顺序':uid[:1],'严格逆向筛选＋UID':strictuid[:1],'严格逆向筛选＋原排序':strictranked[:1],'前向复核后首个达标':valid[:1]}
        for method,selected in choices.items():
            x=selected[0] if selected else None
            mechanisms.append(dict(group_id=ref['group_id'],method=method,returned=x is not None,pass_true=bool(x and x['forward']['pass_true']),
                uid=x['candidate']['uid'] if x else '',forward_calls=scanned if method=='前向复核后首个达标' else 0))
        ranking.append(dict(group_id=ref['group_id'],pool_size=len(pool),valid_count=len(valid),
            first_valid_rank=next((i+1 for i,x in enumerate(pool) if x['forward']['pass_true']),None),
            internal_full=sum(x['candidate']['full_match'] for x in pool),forward_valid=sum(x['forward']['pass_true'] for x in pool)))
    mechsummary=[]
    for method in dict.fromkeys(x['method'] for x in mechanisms):
        rr=[x for x in mechanisms if x['method']==method]
        mechsummary.append(dict(method=method,n=20,returned=sum(x['returned'] for x in rr),pass_true=sum(x['pass_true'] for x in rr),mean_forward_calls=statistics.mean(x['forward_calls'] for x in rr)))
    coverage={k:sum(any(x['forward']['pass_true'] for x in ref['pool'][:k]) for ref in refs) for k in [1,3,5,12]}
    calls=[e.read(p) for p in sorted((OUT/'calls').glob('*/*.json')) if not p.stem.endswith('_request')]
    responses=[a for rec in calls for a in rec['attempts']]
    selection=[e.read(p) for p in (OUT/'selection').glob('*.json')];fw=[e.read(p) for p in (OUT/'forward').glob('*.json')]
    engineering={'unique_selection_calls':len(selection),'unique_forward_calls':len(fw),
        'selection_adapter_errors':sum(bool(x['response'].get('adapter_error')) for x in selection),
        'forward_adapter_errors':sum(bool(x['response'].get('adapter_error')) for x in fw),
        'selection_median_sec':statistics.median(x['elapsed_sec'] for x in selection),
        'selection_p95_sec':float(np.percentile([x['elapsed_sec'] for x in selection],95)),
        'forward_median_sec':statistics.median(x['elapsed_sec'] for x in fw)}
    stats={'summary':summary,'effects':effects,'input_effects':input_effects,'transitions':transitions,'variants':variants,'mechanism_summary':mechsummary,'coverage':coverage,
        'ranking':ranking,'engineering':engineering,'calls':len(calls),'attempts':len(responses),'api_success':sum(bool(x.get('success')) for x in responses),
        'models':dict(Counter(x.get('model_returned') for x in responses)),'fingerprints':dict(Counter(x.get('system_fingerprint') for x in responses)),
        'tokens':sum((x.get('usage') or {}).get('total_tokens',0) for x in responses),'completion':e.read(OUT/'completion.json')}
    e.save(DELIVERY/'统计汇总.json',stats);write_csv('分组汇总.csv',summary);write_csv('分类型结果.csv',variants);write_csv('选型机制结果.csv',mechanisms)
    flat=[]
    for r in rows:
        c=byid[r['case_id']];f=r['true_forward'] or {};cf=cfg(r['candidate'])
        flat.append(dict(case_id=r['case_id'],group_id=r['group_id'],domain=c['domain'],variant=VAR[r['variant']],arm=LABEL[r['arm']],
            text=c['text'],true_constraints=json.dumps(c['gold'],ensure_ascii=False),parsed=json.dumps(r['input'],ensure_ascii=False),
            input_correct=r['input_correct'],returned=r['returned'],pass_true=r['pass_true'],self_only=r['self_only'],
            failure=reason(r,c['gold']),forward_hover_min=f.get('hover_min'),target_min=c['gold']['endurance_min'],
            warnings='；'.join(f.get('warnings') or []),motor=cf[0],prop=cf[1],esc=cf[2],battery=cf[3],frame=cf[4],questions=r['questions'],rounds=r['rounds']))
    write_csv('全部240条配置与复评.csv',flat)
    pflat=[]
    for ref in refs:
        for i,x in enumerate(ref['pool'],1):
            pflat.append(dict(group_id=ref['group_id'],rank=i,uid=x['candidate']['uid'],full_match=x['candidate']['full_match'],endurance_ratio=x['candidate']['endurance_ratio'],
                forward_hover_min=x['forward']['hover_min'],pass_true=x['forward']['pass_true'],warnings='；'.join(x['forward']['warnings']),**dict(zip(['motor','prop','esc','battery','frame'],cfg(x['candidate'])))))
    write_csv('正确输入Top12候选复评.csv',pflat)
    # Main chart: separate parsing outcome and engineering outcome.
    fig,axes=plt.subplots(1,2,figsize=(12.8,4.4));xx=np.arange(4)
    for ax,metric,title in [(axes[0],'input_correct','约束与任务真值完全一致'),(axes[1],'pass_true','首选配置按真实任务复评达标')]:
        vals=[x[metric] for x in summary];ax.bar(xx,vals,color=COLORS,width=.63)
        for i,v in enumerate(vals):ax.text(i,v+1,f'{v}/60\n{v/60:.1%}',ha='center',va='bottom',fontsize=11)
        ax.set_xticks(xx,[LABEL[a] for a in ARMS],rotation=10);ax.set_ylim(0,73);ax.set_yticks([0,15,30,45,60]);ax.set_ylabel('需求文本数');ax.set_title(title,pad=16);ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
    fig.suptitle('同库、同选型器：澄清是否改善最终配置？',fontsize=17,y=1.04)
    fig.text(.5,-.05,'60条文本来自20个任务；达标要求：构型、电池、续航均符合，且前向评估无安全告警。',ha='center',fontsize=10,color='#526174')
    savefig(fig,'图1_解析与最终配置.png')
    fig,axes=plt.subplots(1,2,figsize=(12.8,4.5))
    for ax,metric,title in [(axes[0],'input_correct','约束正确数 / 每类20条'),(axes[1],'pass_true','最终配置达标数 / 每类20条')]:
        mat=np.array([[next(x[metric] for x in variants if x['variant']==v and x['arm']==a) for a in ARMS] for v in VAR])
        ax.imshow(mat,cmap='YlGnBu',vmin=0,vmax=20,aspect='auto')
        ax.set_xticks(range(4),[LABEL[a] for a in ARMS],rotation=10);ax.set_yticks(range(3),list(VAR.values()));ax.set_title(title,pad=15)
        for (i,j),v in np.ndenumerate(mat):ax.text(j,i,f'{v}/20',ha='center',va='center',color='white' if v>12 else '#153544',fontsize=13)
    fig.suptitle('完整、缺失、歧义需求的分层结果',fontsize=17,y=1.04);savefig(fig,'图2_需求类型分层.png')
    fig,axes=plt.subplots(1,2,figsize=(12.8,4.8))
    reasons=['无配置／未派发','性能计算失败','构型或电池不符','续航不足','触发安全告警','复评达标'];bottom=np.zeros(4)
    for lab,col in zip(reasons,['#c3cbd3','#9b779b','#e4af59','#d66c58','#c6b24d','#27837e']):
        vals=[sum(reason(r,byid[r['case_id']]['gold'])==lab for r in rows if r['arm']==a) for a in ARMS]
        axes[0].bar(range(4),vals,bottom=bottom,label=lab,color=col)
        for i,v in enumerate(vals):
            if v>=3:axes[0].text(i,bottom[i]+v/2,str(v),ha='center',va='center',fontsize=10)
        bottom+=vals
    axes[0].set_xticks(range(4),[LABEL[a] for a in ARMS],rotation=12);axes[0].set_ylim(0,63);axes[0].set_ylabel('文本数');axes[0].set_title('失败原因（按图例顺序归类）');axes[0].legend(fontsize=9,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.19))
    ks=list(coverage);vals=list(coverage.values());axes[1].plot(ks,vals,'o-',color='#1e6675',lw=2)
    for k,v in zip(ks,vals):axes[1].annotate(f'{v}/20',(k,v),textcoords='offset points',xytext=(0,10),ha='center')
    axes[1].set_ylim(0,23);axes[1].set_xticks(ks);axes[1].set_xlabel('检查原V2返回结果的前K项');axes[1].set_ylabel('至少有一个复评达标配置的任务数');axes[1].set_title('正确输入下的候选覆盖率');axes[1].grid(alpha=.18)
    fig.suptitle('需求解释正确之后，选型器还有哪些损失？',fontsize=17,y=1.03);savefig(fig,'图3_失败归因与候选覆盖.png')
    # Reproducible illustrative cases: one major rule unit failure, first LLM rescue, first reference recheck rescue.
    chosen=['T01_explicit']
    for c in cases:
        pair={r['arm']:r for r in rows if r['case_id']==c['case_id']}
        if not pair['llm']['pass_true'] and pair['llm_confirm']['pass_true']:
            chosen.append(c['case_id']);break
    case_sections=[]
    for cid in chosen:
        c=byid[cid];rr=[r for r in rows if r['case_id']==cid]
        tr=[]
        for r in rr:
            f=r['true_forward'] or {};conf=cfg(r['candidate'])
            tr.append([LABEL[r['arm']],f'{r["input"]["mass_kg"]:g} kg / {r["input"]["mass_basis"]}' if r['input'] else '-',str(r['input']['endurance_min']) if r['input'] else '-',conf[0],conf[1],conf[3],str(f.get('hover_min','-')),reason(r,c['gold'])])
        case_sections+=['### '+cid+'：'+c['scenario'],'',c['text'],'',table(['路径','解释质量与口径','解释时间/min','电机','桨','电池','真实复评/min','结果'],tr),'']
        if cid=='T01_explicit':
            case_sections+=[table(['路径','机架尺寸/mm','系统整机估价/元','原选型器full_match'],[[LABEL[r['arm']],r['candidate']['aircraft']['frame_mm'],r['candidate']['aircraft'].get('estimated_price_cny'),r['candidate']['full_match']] for r in rr if r['candidate']]),'',
                '这个例子展示了“解析错误仍可能通过单一性能指标”：把1320秒读成1320分钟后，原V2返回了更大的降级候选；它在真实22分钟目标下可能通过前向检查，但尺寸和估价明显增大。因此必须同时观察解释正确性、性能、成本与尺寸。此处估价包含预测部件价，用于展示系统输出变化。','']
    first_rank_rescue=next((r for r in refs if r['pool'] and not r['pool'][0]['forward']['pass_true'] and any(x['forward']['pass_true'] for x in r['pool'])),None)
    if first_rank_rescue:
        p=first_rank_rescue['pool'];best=next(x for x in p if x['forward']['pass_true']);old=p[0];gid=first_rank_rescue['group_id']
        case_sections+=['### '+gid+'：同一正确任务内更换候选','',table(['方案','电机','桨','电池','前向悬停/min','安全告警'],[[name,*[cfg(x['candidate'])[i] for i in [0,1,3]],x['forward']['hover_min'],'；'.join(x['forward']['warnings']) or '无'] for name,x in [('原Top1',old),('首个复评达标候选',best)]]),'']
    manifest=e.read(OUT/'manifest.json');catalog=e.read(OUT/'catalog_start.json')
    reference_pass=coverage[1];reference_internal=sum(bool(r['pool'] and r['pool'][0]['candidate']['full_match']) for r in refs)
    ss={s['arm']:s for s in summary}
    refrows=[[m['method'],rate(m['returned'],20),rate(m['pass_true'],20),f'{m["mean_forward_calls"]:.2f}'] for m in mechsummary]
    sections=[
        '# FlyEval：从自然语言需求到配置推荐的端到端实验汇报','',
        '实验日期：2026-11-16。本文记录已实际运行的模型调用、数据库选型与性能复评。',
        '', '## 一、先看结果','',
        f'大模型解析路径加入脚本澄清后，约束完全正确数由 {ss["llm"]["input_correct"]}/60 变为 {ss["llm_confirm"]["input_correct"]}/60；最终首选配置按真实任务复评达标数由 {ss["llm"]["pass_true"]}/60 变为 {ss["llm_confirm"]["pass_true"]}/60。',
        f'规则路径的对应配置达标数由 {ss["rule"]["pass_true"]}/60 变为 {ss["rule_confirm"]["pass_true"]}/60。澄清的配对变化详见第三节，所有失败均计入分母。',
        f'正确参数直接输入原 V2 时，Top1 达标 {reference_pass}/20，检查原返回候选前12项可覆盖 {coverage[12]}/20。需求理解与配置推荐需要分别验证。','',
        '![总览](图1_解析与最终配置.png)','',
        '## 二、实验怎么做','',
        '### 1. 任务和对照组','',
        '从原50任务表中按文件顺序取每个领域前2条，共10个领域、20个基础任务。奇数任务保持原整机质量；偶数任务改为原质量×0.35的载荷任务，形成10个整机质量任务和10个载荷质量任务。每个任务构造完整、缺失、歧义三种文本，共60条。其中5条完整文本采用克、秒、千米表述，用于检验单位换算。任务与脚本回复在模型调用之前冻结。',
        '',table(['对照','需求处理','配置生成'],[[LABEL[a],('原项目纯规则解析器' if a.startswith('rule') else '同一模型＋证据字段规范')+('，最多2轮脚本澄清' if a.endswith('_confirm') else '，缺省值直接提交'),'原V2，同库同用途权重'] for a in ARMS]),'',
        '每条需求的首次解析只运行一次，确认与不确认两条路径复用该结果。确认控制器根据缺失字段、歧义口径或证据缺失决定提问；脚本用户仅回答被询问的字段组，随后重新调用原解析器或同一个大模型。参考答案不进入首次模型请求。质量口径、质量数值属于同一句质量回答；时间口径与分钟数同理。规则澄清控制器与大模型字段规范为本实验隔离原型。',
        '', '无澄清的规则路径保留原解析器的场景默认行为；大模型空字段以统一页面默认值补全（四旋翼、0.5 kg载荷、17 min、海拔50 m、LiPo）。因此两类解析器的横向差异还包含默认策略差异；主要效应采用各解析器内部有无澄清的配对比较。',
        '', '### 2. 同一配置按真实任务复评','',
        '选型固定完整数据库9、任务领域用途、气动外形2和系数2.4。前向评估固定25℃、辅助电流0.6 A，保留推荐的电机、螺旋桨、电池容量、电池体系与机架尺寸，保持实际推荐构型。质量数值、质量口径、海拔及目标时间取自原始任务真值。没有把大模型误解后的任务条件当作测试真值。',
        '', '最终配置达标 = 返回配置 ∧ 构型符合 ∧ 电池体系符合 ∧ 前向评估成功 ∧ 双精度输出悬停时间≥任务目标 ∧ 无评估器安全告警。时间读取 basic_info.hover_time_min 的两位小数值；不使用页面的一位小数展示值。这里的“双精度输出”指两位小数输出，不代表物理测量精度。',
        '', '同时按解析器自己理解的条件评估一次，统计“自身条件下达标、真实任务下失败”的配置。全部任务保留在分母中；原V2的无结果、参数错误、复评失败均不剔除。',
        '', '## 三、需求处理是否改善最终配置','',
        table(['处理路径','约束完全正确','返回配置','真实任务达标','仅自身条件达标','平均询问字段数'],[[s['label'],rate(s['input_correct'],60),rate(s['returned'],60),rate(s['pass_true'],60),str(s['self_only']),f'{s["mean_questions"]:.2f}'] for s in summary]),'',
        table(['配对比较','配置达标率变化（95%区间）','失败→达标','达标→失败','约束错误→正确'],[[LABEL[a]+' → '+LABEL[a+'_confirm'],fmtci(effects[a]),transitions[a]['rescued'],transitions[a]['lost'],transitions[a]['corrected_inputs']] for a in ['rule','llm']]),'',
        '区间以20个基础任务为聚类单位，配对bootstrap 10,000次，固定随机种子20261116。每个任务的三种文本一起重采样。模型温度0.1，每条首次解析仅一次；区间衡量任务差异，不包含重复调用随机性。',
        '',table(['路径','解释错误但性能通过','解释正确且性能通过'],[[s['label'],s['wrong_input_but_pass'],s['joint_correct_and_pass']] for s in summary]),'',
        '补充交叉统计用于解释错误传播：错误参数有时会推动选型器选择更大的配置，恰好达到真实任务的最低续航要求；这不代表需求理解正确。联合统计为事后诊断，未替代冻结协议中的主要性能指标。',
        '', '![分层](图2_需求类型分层.png)','',
        '完整需求用于测解析、单位与工程映射；缺失和歧义需求用于测默认值风险及澄清收益。原始缺失文本没有唯一的完整意图，真值由预设任务和脚本用户共同定义，所以无澄清路径的“约束正确率”实际反映缺省值对隐藏意图的命中情况。',
        '', '## 四、输入正确以后，推荐机制表现如何','',
        f'20个任务使用完整真值输入原V2。其Top1内部 full_match 为真 {reference_internal}/20，严格前向复评达标 {reference_pass}/20。原V2内部允许目标时间的2%容差；本实验严格按原任务目标复评。这一阈值差异和前逆向模型差异均会造成“内部通过、复评失败”，不能把全部差值归因于算法实现错误。','',
        '冻结每个任务原V2返回的至多12个候选，保留原顺序并逐个前向复评。仅在这一共同候选集合中比较固定UID顺序、内部 full_match 且 endurance_ratio≥1 的严格筛选、原偏好顺序以及按顺序前向复核。严格筛选不引入新候选，也不重新估算电池容量。','',
        table(['候选处理方式','返回率','首选复评达标率','平均在线前向调用数'],refrows),'',
        table(['检查范围']+[f'Top{k}' for k in coverage],[['至少一个复评达标的任务']+[rate(v,20) for v in coverage.values()]]),'',
        '前向复核搜索由同一评估器过滤并计分，反映软件一致性、候选机会与检查成本；它不构成独立的装机或飞行可靠性证据。其余方法的前向调用数记0，表示推荐阶段无需该调用，离线评分仍对所有候选执行。原用途偏好排序沿用项目已有实现，本实验没有训练新推荐算法。','',
        '![归因与候选](图3_失败归因与候选覆盖.png)','',
        '## 五、具体配置与错误传播','',*case_sections,
        '## 六、对论文方法和下一步实现的含义','',
        '1. 把自然语言入口写成“带证据的约束形成与澄清”，明确缺失值、默认值和已确认值的来源。贡献应落在最终配置达标率，而非只报告JSON字段解析率。',
        '2. 单位转换与质量口径必须单独测。规则询问“未说明项”可以消除缺失，却不会自动发现已被错误读成数值的字段；应增加量纲、数值范围和原文对应关系校验。',
        '3. 推荐阶段应统一目标阈值与告警规则，再在共同候选集合里检验排序和前向复核的增益。本次候选覆盖率给出了限定池内可恢复的任务数，未覆盖的任务需要扩大搜索或修改参数求解。',
        '4. 正式论文增加独立工程参考或实测，并分别报告预算/重量/续航偏好的排序质量。这里保留部件价格原始输出，不用尚未完整验证的成本目标替代本实验的需求达标目标。','',
        '## 七、运行记录、范围与复现','',
        f'实际模型调用 {len(calls)} 次，含传输重试共 {len(responses)} 次尝试，成功 {stats["api_success"]} 次；返回模型 {stats["models"]}。同一模型的有无澄清路径使用同一套参数规范。累计计费token字段总和为 {stats["tokens"]:,}。',
        f'实际去重数据库选型 {engineering["unique_selection_calls"]} 次、前向计算 {engineering["unique_forward_calls"]} 次；选型耗时中位数 {engineering["selection_median_sec"]:.2f} s、P95 {engineering["selection_p95_sec"]:.2f} s，前向计算中位数 {engineering["forward_median_sec"]:.3f} s。并行运行，重复参数复用缓存，故不把缓存命中当作新的运行耗时。',
        f'起止目录快照一致：{stats["completion"]["catalog_equal"]}；冻结源文件未改动：{stats["completion"]["source_unchanged"]}。数据库快照包含 {len(catalog.get("rows",[]))} 条动力记录；曲线表统计：{catalog.get("curve_table_counts")}。',
        '', '本次为60条合成文本、20个基础任务上的原型实验；澄清由预设脚本用户完成，尚未进行专家独立标注、真实用户实验、台架或飞行测试。比较范围是规则/大模型解析与澄清，并非“大模型直接生成整机配置”的对比。性能结果为FlyEval模型预测；评估器未显式接收电调型号，所以无告警不等于完整四部件装机兼容性认证。',
        '', '文件索引：全部240条配置与复评.csv（逐条配置、真值、解释、告警）；正确输入Top12候选复评.csv（候选顺序与达标）；统计汇总.json（统计与区间）；原始记录目录（API请求/回复、数据库快照、冻结协议、选型及前向请求）；复现实验代码。',
        '', '离线复核：使用 experiment.py 的缓存与 report.py 重算统计。包内 replay.py 禁止模型与数据库访问，并核对240条结果与保存记录完全一致。']
    md='\n'.join(sections)+'\n';md=md.replace('双精度输出悬停时间','两位小数悬停时间').replace('这里的“双精度输出”指两位小数输出，不代表物理测量精度。','')
    (DELIVERY/'实验汇报.md').write_text(md,encoding='utf-8')
    make_pdf(md)
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    return stats

def make_pdf(md):
    from reportlab.pdfgen import canvas
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak,KeepTogether
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.enums import TA_LEFT
    pdfmetrics.registerFont(TTFont('CN','C:/Windows/Fonts/msyh.ttc',subfontIndex=0))
    styles=getSampleStyleSheet()
    for name,size,leading,col in [('BodyCN',9.4,15,'#26374a'),('TitleCN',21,30,'#174c63'),('H1CN',14,22,'#174c63'),('H2CN',11.5,19,'#246e7d'),('CellCN',7.3,11,'#26374a')]:
        styles.add(ParagraphStyle(name,fontName='CN',fontSize=size,leading=leading,textColor=colors.HexColor(col),spaceAfter=8,wordWrap='CJK',keepWithNext=name in ['TitleCN','H1CN','H2CN']))
    story=[];lines=md.splitlines();i=0;width=487
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            data=[]
            while i<len(lines) and lines[i].startswith('|'):
                parts=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',x) for x in parts):data.append(parts)
                i+=1
            n=max(map(len,data));data=[r+['']*(n-len(r)) for r in data]
            widths=[width/n]*n
            if n==8:widths=[48,58,39,79,67,76,43,77]
            elif n==6:widths=[82,79,72,76,73,105]
            elif n==4:widths=[170,108,108,101]
            elif n==3:widths=[100,195,192]
            elif n==5:widths=[105,96,96,95,95]
            widths=[w*width/sum(widths) for w in widths]
            cells=[[Paragraph(escape(str(x)),styles['CellCN']) for x in r] for r in data]
            t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e4eff3')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),.8,colors.HexColor('#aac3ce')),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#dce4e8')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f6f8fa')])]))
            story.extend([t,Spacer(1,11)]);continue
        if line.startswith('!['):
            path=DELIVERY/re.search(r'\]\((.+)\)',line).group(1)
            from PIL import Image as PILImage
            with PILImage.open(path) as im:w,h=im.size
            story.extend([Image(str(path),width=width,height=width*h/w),Spacer(1,10)])
        elif line.startswith('# '):story.append(Paragraph(escape(line[2:]),styles['TitleCN']))
        elif line.startswith('## '):story.append(Paragraph(escape(line[3:]),styles['H1CN']))
        elif line.startswith('### '):story.append(Paragraph(escape(line[4:]),styles['H2CN']))
        else:story.append(Paragraph(escape(line),styles['BodyCN']))
        i+=1
    def footer(c,doc):
        c.saveState();c.setFont('CN',8);c.setFillColor(colors.HexColor('#647586'));c.drawString(54,30,'FlyEval | 需求到配置端到端实验 | 2026-11-16');c.drawRightString(541,30,str(doc.page));c.restoreState()
    SimpleDocTemplate(str(DELIVERY/'实验汇报.pdf'),pagesize=(595.28,841.89),rightMargin=54,leftMargin=54,topMargin=43,bottomMargin=49,title='FlyEval需求到配置端到端实验汇报',author='FlyEval研究实验').build(story,onFirstPage=footer,onLaterPages=footer)

if __name__=='__main__':analyse()
