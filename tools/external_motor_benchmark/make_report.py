"""Publish a readable report and a searchable, offline HTML case table."""
import html,json,re,hashlib
from pathlib import Path
from collections import Counter

OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-benchmark-20261023'
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
summary=read('summary.json');coverage=read('coverage.json');runs=read('results.json')
ci={r['case_id']:r for r in cases};cv={r['case_id']:r for r in coverage};ri={(r['case_id'],r['mode']):r for r in runs}
TIERS={'source_hover_with_standard_environment':'悬停条件测试（标准环境）',
 'exploratory_flight_time_or_condition_proxy':'探索测试（条件有差异）',
 'outside_ui_weight_range':'已知起飞重量低于0.5kg',
 'insufficient_mass_or_endurance':'缺同工况起飞重量/航时'}
def pct(n,d):return f'{n}/{d}（{n/d:.1%}）'if d else '不适用'
def mot(r):
 m=r['motor'];return f"{m['count']} × {m['brand'] or '品牌未公开'} {m['model']}"+(f" KV{m['kv']}"if m['kv']else '（KV未公开）')
def md(s):return str(s).replace('|','/').replace('\n',' ')
def motorlabel(run):
 c=run.get('response',{}).get('candidates',[])
 return c[0]['motor']['brand']+' '+c[0]['motor']['model']if c else '无结果'

lines=['# 100条公开无人机电机配置与FlyEval实测报告','',
 '采集及运行日期：2026-10-23。数据来自厂家官网目录、整机规格及官方手册。', '',
 '**已完成100条配置整理、100条库覆盖核对，以及19条需求在两种数据库模式下的38次实际选型调用。**', '',
 '本次能报告“已有配置复现率”和“模型内条件通过率”，还不能给出独立验证的物理正确率。', '',
 '## 实测结果','',
 '| 指标 | 默认实测库（mode 0） | 全库（mode 9） |',
 '| --- | ---: | ---: |']
for label,key in [('返回候选方案','success'),('第一推荐命中厂家电机（含KV）','top1_hits'),('前12推荐包含厂家电机（含KV）','topk_hits'),('第一推荐通过模型内检查','model_checks_pass')]:
 a=summary['evaluations']['0/source_hover_with_standard_environment'];b=summary['evaluations']['9/source_hover_with_standard_environment']
 lines.append(f"| {label}（12条悬停条件案例） | {pct(a[key],a['n'])} | {pct(b[key],b['n'])} |")
for label in ['exact_hits']:
 a=summary['coverage']['0'];b=summary['coverage']['9']
 lines.append(f"| 原电机型号及KV已收录（77条身份完整记录） | {pct(a[label],77)} | {pct(b[label],77)} |")
lines+=['',
 '“模型内检查”仅要求预测悬停航时达到目标的98%、剩余质量预算非负、全重模式质量误差不超过0.02kg、推重比大于1，并且没有部分匹配警告。它使用项目自己的预测值，不能称为真实正确率，也不是完整的电调/热/结构安全检查。', '',
 '12条悬停案例中，只有Holybro X650的原电机（MN4014 KV330）在库内。因此在“原电机已收录”子集上，Top12为0/1，样本太少，无法评价排序算法的普遍水平。', '',
 '## 100条记录的范围与缺项','',
 '100条配置对应93个平台。7条额外记录是同一平台的不同电机型号/KV配置，不是换接收机或附送遥控器后重复计数。配置不等于实测装机个体；本次是厂家销售配置/套件配置资料集。', '',
 '| 官网来源 | 配置数 |', '| --- | ---: |',
 '| BETAFPV | 34 |','| DarwinFPV | 25 |','| iFlight | 17 |','| Holybro | 9 |','| Sub250 | 10 |','| Foxtech / Tarot | 5 |','',
 '样本明显偏向公开规格较充分的FPV、影视航拍和科研套件。工业巡检、消防、重载运输的样本较少，不能据此代表整个无人机市场。', '',
 '| 测试分组 | 条数 | 处理方式 |','| --- | ---: | --- |',
 '| 同工况起飞重量/悬停航时可用 | 12 | 以标准海平面环境实际逆选 |',
 '| 普通飞行航时、不同电池条件或载荷模式 | 7 | 实际运行，单独统计探索结果 |',
 '| 起飞重量明确低于0.5kg | 7 | 超出当前UI范围，未将重量强行改成0.5kg |',
 '| 缺同工况起飞重量或航时 | 74 | 做电机库核对，未捏造输入批量打分 |','',
 '74条缺项记录中也有大量小型机，只是没有完整带电池起飞重量；不能把“7条重量范围外”理解成其余93条都在项目支持范围内。23条未完整公开品牌或KV的记录，不计入严格库覆盖率的分母77。', '',
 '## 本项目目前暴露的问题','',
 '1. **电机库对这批案例的覆盖不足。**77条能完整识别品牌、型号、KV的记录，只有3条能在库中找到；默认库和全库都一样。已确认收录的是X650的MN4014 KV330、RHEA160的U8 Lite KV85、GAIA160MP的P80 III KV100。未把MN6007 II等有明确代际差别的型号当成MN6007命中。',
 '2. **能算出方案不等于能装回原机架。**当前调用没有输入现有机架、最大桨径或固定电压约束。它会重新推荐机架和动力。若需求是“给这架现有无人机换电机”，必须增加这些约束后再评测。',
 '3. **厂家参数口径不统一。**空重不能直接当起飞重量；最大起飞重量不能与空载航时拼接；巡航/自由飞航时不能直接当悬停航时。',
 '4. **来源不一定是独立实验。**厂家页面和手册中的航时缺少完整海拔、温度、风、电池截止条件，无法独立验证推荐方案的真实续航和热安全。','',
 '## 已有机架适配的额外核对','',
 '仅在来源明确提供轴距时，比较第一推荐桨径与来源轴距。如果桨径比整个原机轴距还大，就无法维持该原机架。通过这个宽松界限也不代表通过完整几何检查。该检查没有参与重新设计场景的型号命中评分。','',
 '| 案例 | 来源轴距mm | 默认第一推荐桨径mm | 全库第一推荐桨径mm |', '| --- | ---: | ---: | ---: |']
for r in cases:
 if not r.get('wheelbase_mm')or(r['case_id'],0)not in ri:continue
 vals=[]
 for mode in [0,9]:
  run=ri[(r['case_id'],mode)];cc=run.get('response',{}).get('candidates',[])
  vals.append(f"{cc[0]['propeller']['diameter_inch']*25.4:.1f}"if cc else '无')
 lines.append(f"| {r['case_id']} {r['aircraft_model']} | {r['wheelbase_mm']:g} | {vals[0]} | {vals[1]} |")
lines+=['','## 探索测试结果（不并入悬停组）','',
 '| 模式 | 案例数 | 返回结果 | Top12复现厂家电机 | 模型内检查 |','| --- | ---: | ---: | ---: | ---: |']
for mode,label in [(0,'默认实测库'),(9,'全库')]:
 a=summary['evaluations'][f'{mode}/exploratory_flight_time_or_condition_proxy']
 lines.append(f"| {label} | {a['n']} | {pct(a['success'],a['n'])} | {pct(a['topk_hits'],a['n'])} | {pct(a['model_checks_pass'],a['n'])} |")
lines+=['',
 '探索组含4条iFlight重量/航时使用不同容量电池的记录、Foxtech T960普通飞行航时，以及Toruk13/15的6kg载荷7min飞行条件。Toruk采用项目载荷模式，让项目估算全重；这与直接使用厂家实测起飞重量有区别。', '',
 '## 实际选型逐条结果','',
 '| ID | 机型 | 输入质量kg / 模式 | 时间min / 口径 | 默认第一推荐 | 全库第一推荐 | 默认/全库模型内检查 |',
 '| --- | --- | --- | --- | --- | --- | --- |']
for r in cases:
 if(r['case_id'],0)not in ri:continue
 a=ri[(r['case_id'],0)];b=ri[(r['case_id'],9)]
 weight=a['request']['input_weight_kg'];wm='载荷'if a['request']['weight_mode']==1 else '全重'
 lines.append(f"| {r['case_id']} | {md(r['aircraft_model'])} | {weight:g} / {wm} | {r['endurance_min']:g} / {r['endurance_kind']} | {motorlabel(a)} | {motorlabel(b)} | {'通过'if a.get('top1_model_checks_pass')else '未通过'} / {'通过'if b.get('top1_model_checks_pass')else '未通过'} |")
lines+=['','## 100条用途与电机配置总表','',
 '点击机型名称打开厂家来源。未公开的数据保留为空；原文摘录、桨、电池、来源缓存及测试响应见同目录HTML和JSON文件。','',
 '| ID | 用途 | 机型及来源 | 电机组 | 桨 | 默认库收录 | 评测分组 |',
 '| --- | --- | --- | --- | --- | --- | --- |']
for r in cases:
 cov=cv[r['case_id']];st='已收录'if cov['mode0']['exact_motor_covered']else '身份不全'if not cov['identity_complete']else '未收录'
 lines.append(f"| {r['case_id']} | {r['use_category']} | [{md(r['aircraft_model'])}]({r['source']['url']}) | {md(mot(r))} | {md(r['propeller_model']or '未结构化/未公开')} | {st} | {TIERS[r['evaluation_tier']]} |")
lines+=['','## 可复跑与证据','',
 '- `cases.jsonl`：100条配置及逐字段证据、来源URL、源文件哈希、缺项与口径。',
 '- `coverage.json` / `database_catalog.json`：两种库的逐条型号匹配与只读目录快照。',
 '- `results.json` / `runs/`：38次实际请求与原始候选响应。',
 '- `summary.json`：所有指标的分子、分母、引擎与数据哈希。',
 '- `sources/`：官网响应缓存、获取日期、URL和官方手册。抓取失败也保留元数据，但不作为案例证据。', '',
 '运行使用本项目工作区的`selection_v2_engine.php`和本机数据库，不导入答案电机、不修改原算法、不放宽项目参数范围。日志通过现有环境开关禁用。数据库价格可能随其他正常更新改变，因此后续复跑排序可能变化；本次的完整响应已留存。', '',
 '输入采用0m海拔、项目默认气动形状2/系数2.4。用途按厂家定位映射到项目用途编号，远航FPV映射悬停/长航时目标，自由飞映射特技。LiPo/Li-ion类别按厂家悬停测试电池选择；没有锁定原电池容量和串数。原电机型号没有传给选型器。', '',
 '本次评的是确定数值输入后的选型引擎，未调用自然语言大模型解析，因此不能代替Agent端到端正确率。它与此前合成需求集的解析准确率是不同指标。', '',
 '若要得出可用于论文的“选型正确率”，建议先补充本项目目标范围内的工业/科研实测案例，并为每条案例提供起飞重量、载荷、电池、桨、海拔、温度及悬停电流/航时；然后验证推力、续航误差、尺寸适配和电流余量，允许多个合格电机作为正确答案。', '',
 f"本次引擎SHA256：`{summary['engine_sha256']}`。",'']
(OUT/'report.md').write_text('\n'.join(lines),encoding='utf-8')

data=dict(cases=cases,coverage=coverage,runs=runs,summary=summary,tiers=TIERS)
payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
page=r'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>100条无人机电机配置与FlyEval测试</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f9;color:#17283d;font:15px/1.6 "Microsoft YaHei",system-ui,sans-serif}main{max-width:1540px;margin:auto;padding:32px 24px}h1{font-size:28px;margin:0 0 8px}h2{font-size:20px;margin:30px 0 12px}p{margin:8px 0 14px}a{color:#1661af}header{margin-bottom:22px}.sub{color:#56677c}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}.card{background:#fff;border:1px solid #dce3eb;border-radius:10px;padding:18px}.num{font-size:32px;font-weight:700;color:#164d77}.callout{background:#eaf1fb;border-left:4px solid #2467a1;padding:15px 18px;margin:20px 0}.scroll{overflow:auto;background:#fff;border:1px solid #dce3eb;border-radius:8px}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #e3e9f0;padding:11px 12px}th{background:#e9eef5;position:sticky;top:0;white-space:nowrap;font-weight:600}td{font-size:13px}tbody tr:hover{background:#f2f7fc}.toolbar{display:flex;flex-wrap:wrap;gap:12px;margin:14px 0}input,select,button{font:inherit;border:1px solid #bcc9d7;border-radius:6px;padding:9px;background:#fff}input{min-width:290px}button{color:#164d77;cursor:pointer}button:hover{background:#eaf1fb}.nowrap{white-space:nowrap}.small{font-size:12px;color:#596b7f}.ok{color:#126445}.bad{color:#a03d22}.pill{background:#edf2f8;border-radius:4px;padding:2px 6px;display:inline-block}#caseTable{min-width:1260px}#details{background:white;border:1px solid #c9d6e6;border-radius:10px;padding:22px;margin-top:22px;scroll-margin-top:12px}pre{background:#f2f4f7;border-radius:6px;padding:12px;overflow:auto;white-space:pre-wrap;font:12px/1.6 Consolas,monospace}blockquote{border-left:3px solid #c5d6e8;margin:8px 0;padding:7px 14px;background:#f6f9fc;font-size:13px}details{margin:10px 0}summary{cursor:pointer;color:#1b578c}.footer{margin-top:30px;color:#5a6b7c}@media(max-width:700px){main{padding:20px 12px}.cards{grid-template-columns:repeat(2,1fr)}h1{font-size:23px}input{min-width:100%;width:100%}}
</style><main><header><h1>100条无人机电机配置与FlyEval测试</h1><div class="sub">2026-10-23 · 厂家官方资料 · 100条配置 / 93个平台 · 38次本机选型调用</div></header>
<div class="cards"><div class="card">配置案例<div class="num">100</div><div class="small">6家官方来源，93个平台</div></div><div class="card">实际逆选案例<div class="num">19</div><div class="small">12条悬停条件 + 7条探索条件</div></div><div class="card">原电机库覆盖<div class="num">3 / 77</div><div class="small">品牌、型号、KV完整的记录</div></div><div class="card">悬停组Top12复现<div class="num">0 / 12</div><div class="small">两种数据库模式均未复现</div></div></div>
<div class="callout"><strong>结论：这批案例暴露了电机库覆盖和原机架约束的缺口。</strong><br>0/12是厂家电机型号复现率，不能解读成所有推荐方案物理错误。模型内条件通过也不能代替独立实测正确率。12条中仅1条的原电机在库，不能据此判断排序算法的普遍水平。</div>
<h2>实际测试结果</h2><div class="scroll"><table id="metrics"></table></div>
<p class="small">悬停组使用厂家同工况质量与悬停时间，补充标准海平面环境；电机型号没有作为选型输入。原机架、桨径、电压和电池容量未锁定。模型内检查只核对预测航时、质量预算、推重比及警告，不是独立正确率。</p>
<h2>100条用途与动力配置</h2><p>每条保留厂家来源、原文摘录及缺项。不同接收机和遥控器套装已合并；不同KV/电机配置保留，共用平台编号。样本以FPV和航拍机为主，Holybro与Foxtech来源共14条。</p>
<div class="toolbar"><input id="search" aria-label="搜索机型用途电机" placeholder="搜索机型、用途、电机或KV"><select id="use" aria-label="筛选用途"><option value="">全部用途</option></select><select id="tier" aria-label="筛选评测分组"><option value="">全部评测分组</option></select><select id="mode" aria-label="数据库模式"><option value="0">默认实测库</option><option value="9">全库</option></select><span id="count"></span></div>
<div class="scroll"><table id="caseTable"><thead><tr><th>ID / 用途</th><th>机型与来源</th><th>电机组</th><th>桨 / 电池</th><th>质量 / 航时</th><th>库覆盖 / 评测</th><th>本项目第一推荐</th><th>证据</th></tr></thead><tbody id="rows"></tbody></table></div>
<section id="details" hidden></section>
<h2>本次未直接逆选的81条</h2><p>7条明确起飞重量小于0.5kg，超出当前UI范围。74条缺同工况起飞重量或航时，其中也包含大量微型机。未把空重当起飞重量，未把飞行时间统一当悬停时间，也未用默认数字补成100个评分输入。</p>
<p>23条未完整公开品牌或KV，因此严格库覆盖率以77条为分母。100条均已完成能做的库核对。来源中的版本冲突、不同电池测试和未公开字段在“证据”里单独保留。</p>
<div class="footer"><a href="report.md">完整文字报告</a> · <a href="cases.jsonl">100条结构化数据</a> · <a href="results.json">38次原始请求与响应</a> · <a href="summary.json">指标及版本哈希</a><br>本页完全离线可用，无外部脚本。选型引擎与生产数据未因本测试修改。</div>
</main><script id="benchmark-data" type="application/json">__DATA__</script><script>
const D=JSON.parse(document.getElementById('benchmark-data').textContent), $=id=>document.getElementById(id), esc=x=>String(x??'未公开').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const CV=Object.fromEntries(D.coverage.map(x=>[x.case_id,x])),RUN=Object.fromEntries(D.runs.map(x=>[x.case_id+'/'+x.mode,x]));
function motor(r){let m=r.motor;return `${m.count} × ${m.brand||'品牌未公开'} ${m.model} ${m.kv?'KV'+m.kv:'（KV未公开）'}`}
function rate(n,d){return `${n}/${d} (${(n/d*100).toFixed(1)}%)`}
let A=D.summary.evaluations['0/source_hover_with_standard_environment'],B=D.summary.evaluations['9/source_hover_with_standard_environment'];
$('metrics').innerHTML='<thead><tr><th>12条悬停条件案例</th><th>默认实测库</th><th>全库</th></tr></thead><tbody>'+[['返回候选方案','success'],['第一推荐命中原电机含KV','top1_hits'],['前12推荐包含原电机含KV','topk_hits'],['第一推荐通过模型内检查','model_checks_pass']].map(([l,k])=>`<tr><td>${l}</td><td>${rate(A[k],A.n)}</td><td>${rate(B[k],B.n)}</td></tr>`).join('')+'</tbody>';
for(const u of [...new Set(D.cases.map(x=>x.use_category))])$('use').add(new Option(u,u));
for(const [k,v]of Object.entries(D.tiers))$('tier').add(new Option(v,k));
function paint(){let q=$('search').value.toLowerCase(),u=$('use').value,t=$('tier').value,m=$('mode').value;
 let rows=D.cases.filter(r=>(!u||r.use_category===u)&&(!t||r.evaluation_tier===t)&&(!q||[r.case_id,r.aircraft_model,r.use_category,motor(r)].join(' ').toLowerCase().includes(q)));
 $('count').textContent=`显示 ${rows.length} / 100 条`;
 $('rows').innerHTML=rows.map(r=>{let v=CV[r.case_id],cov=v['mode'+m],run=RUN[r.case_id+'/'+m],first=run?.response?.candidates?.[0],mass=r.allup_weight_kg!=null?'起飞 '+r.allup_weight_kg+' kg':r.empty_weight_kg!=null?'不含电池 '+r.empty_weight_kg+' kg':r.payload_kg!=null?'载荷 '+r.payload_kg+' kg':'起飞重量未公开';
 return `<tr><td class="nowrap">${r.case_id}<br>${esc(r.use_category)}</td><td><a href="${esc(r.source.url)}" target="_blank" rel="noopener noreferrer">${esc(r.aircraft_model)}</a></td><td>${esc(motor(r))}</td><td>${esc(r.propeller_model)}<br><span class="small">${esc(r.battery_description)}</span></td><td>${esc(mass)}<br>${r.endurance_min!=null?r.endurance_min.toFixed(2)+' min':'航时未录入/未公开'}<br><span class="small">${esc(r.endurance_kind)}</span></td><td><span class="pill ${cov.exact_motor_covered?'ok':'bad'}">${cov.exact_motor_covered?'已收录':v.identity_complete?'未收录':'身份不全'}</span><br><span class="small">${esc(D.tiers[r.evaluation_tier])}</span></td><td>${first?esc(first.motor.brand+' '+first.motor.model)+'<br><span class="small">'+esc(first.propeller.model)+' / '+first.battery.cells+'S<br>模型内检查：'+(run.top1_model_checks_pass?'通过':'未通过')+'</span>':'未直接逆选'}</td><td><button data-case="${r.case_id}">查看</button></td></tr>`}).join('');
 $('rows').querySelectorAll('button').forEach(b=>b.onclick=()=>detail(b.dataset.case));}
function detail(id){let r=D.cases.find(x=>x.case_id===id),m=$('mode').value,run=RUN[id+'/'+m];
 $('details').hidden=false;$('details').innerHTML=`<h2>${id} ${esc(r.aircraft_model)}</h2><p>${esc(motor(r))}<br>平台：${esc(r.platform_group)}<br>来源：<a href="${esc(r.source.url)}" target="_blank" rel="noopener noreferrer">厂家原文</a></p><p>${esc(r.weight_basis||'起飞重量口径不足')}<br>${esc(r.endurance_conditions||'同工况航时信息不足')}</p>${r.source_notes.map(x=>'<p class="bad">'+esc(x)+'</p>').join('')}<details open><summary>电机原文摘录</summary>${r.source.motor_evidence.map(x=>'<blockquote>'+esc(x)+'</blockquote>').join('')}</details><details><summary>质量、航时、电池及桨的原文摘录</summary>${[...r.source.weight_evidence,...r.source.endurance_evidence,...r.source.battery_prop_evidence].map(x=>'<blockquote>'+esc(x)+'</blockquote>').join('')}</details>${run?'<details open><summary>实际选型输入和结果</summary><pre>'+esc(JSON.stringify({request:run.request,top1_exact_motor:run.top1_exact_motor,topk_exact_motor:run.topk_exact_motor,model_checks:run.top1_model_checks,warning:run.warning,candidates:run.response.candidates.map(c=>({motor:c.motor.brand+' '+c.motor.model,prop:c.propeller.model,battery:c.battery.label,aircraft:c.aircraft}))},null,2))+'</pre></details>':'<p>此记录未补造缺失数值，因此未直接运行逆向选型。</p>'}<details><summary>数据记录和来源哈希</summary><pre>${esc(JSON.stringify(r,null,2))}</pre></details>`;$('details').scrollIntoView({behavior:'smooth'});}
['search','use','tier','mode'].forEach(id=>$(id).addEventListener(id==='search'?'input':'change',paint));paint();
</script></html>'''
(OUT/'index.html').write_text(page.replace('__DATA__',payload),encoding='utf-8')
# A compact machine-readable manifest makes it possible to confirm the delivered set.
dump={n:dict(bytes=(OUT/n).stat().st_size,sha256=hashlib.sha256((OUT/n).read_bytes()).hexdigest())for n in ['index.html','report.md','cases.jsonl','coverage.json','results.json','summary.json']}
(OUT/'deliverables.json').write_text(json.dumps(dump,indent=2),encoding='utf-8')
print(json.dumps(dict(report=str(OUT/'report.md'),html=str(OUT/'index.html'),cases=len(cases),runs=len(runs)),ensure_ascii=False))
