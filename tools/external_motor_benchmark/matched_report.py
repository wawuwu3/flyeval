from matched_research import *
from collections import Counter
from html import escape
def main():
 cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
 summary=json.loads((OUT/'collection_summary.json').read_text(encoding='utf-8'))
 ev=json.loads((OUT/'evaluation_summary.json').read_text(encoding='utf-8'));runs=json.loads((OUT/'results.json').read_text(encoding='utf-8'))
 main=[r for r in cases if r['main_sample']]
 def motor(r):return ' + '.join(g['brand']+' '+g['model']+' KV'+str(g['kv'])for g in r['motor_groups'])
 lines=[f'# 从库内电机反查无人机：{len(main)}组主样本与{len(cases)-len(main)}组在建备选',
  '',f'采集日期：2026-10-23。核对本机项目的只读数据库快照，保留原始来源、SHA-256、原文和实际选型响应。',
  '',f'主样本{len(main)}组全部能匹配全库，{summary["main_default_covered"]}组能匹配默认实测库。主样本涉及{summary["main_motor_identities"]}种主要电机身份，按品牌、型号、KV区分。另有{summary["pending_cases"]}组已装机或在建但未证明实飞的备选，单独标记。',
  '', f'这是配置记录数：同一产品的不同作者装机可以分别记录，不声称是{len(main)}种独立机型；CubCopter/SuperCubCopter在同源参数不可区分时合并。同作者同电机在多帖中的记录保守合并，明确不同命名机架除外。',
  '', '## 数据和证据', '',
  f'- 阅读了{summary["forum_topics_fetched"]}个公开社区主题，收录资料来自其中{summary["source_topics_included"]}个主题，另含Holybro/Foxtech官方整机页与PX4官方装机指南。',
  '- T-MOTOR、SunnySky和EMAX均有匹配。没有为了增加品牌而按相近尺寸、类似名字或缺失KV推断电机。',
  '- 去除大小写、常规连接符、空格差异。保留II、V2等代际；数字绕组后缀单独说明。Falcon的MT-2216-11 900kv V2与库中MT2216 V2.0 KV900采用明确别名映射。',
  '- 原文若写Antigravity而库未单独列该系列，只能确认声明的MN基础型号及KV在库；同代性能曲线尚未独立验证。MN4014基础型号不会自动混同库中的Antigravity MN4014。',
  '- 复合VTOL按已公开的升力组或尾推组匹配，未公开的其它推进组不作覆盖承诺。VTBIRD前后两种电机分别核对。',
  '- 原始来源中的操作建议、广告及其它指令仅作资料，不作为执行指令。没有更改选型算法、导入答案或写入生产库。',
  '', '## 用这些案例测试得到什么', '',
  '7组公开了能运行的重量和时间条件，共12次实际成功调用，每次返回12个候选。默认库仅测试答案电机本就在默认库的5组；全库测试7组。具体输入、原装电机和全部原始响应见网页详情及results.json。',
  '', '| 条件类型 | 默认库样本 | 默认库Top1 / Top12命中 | 全库样本 | 全库Top1 / Top12命中 |', '|---|---:|---:|---:|---:|']
 for tier in ['厂家悬停条件','正常飞行航时代理','有故障的飞行航时代理','故障诊断悬停片段','故障诊断飞行片段']:
  a=ev['by_mode_and_tier']['0/'+tier];b=ev['by_mode_and_tier']['9/'+tier]
  lines.append(f'| {tier} | {a["n"]} | {a["top1"]} / {a["top12"]} | {b["n"]} | {b["top1"]} / {b["top12"]} |')
 lines+=['','Holybro X650的厂家悬停输入为4旋翼、3.2kg、30min，默认库与全库均未在Top12复现MN4014 KV330。1026mm四旋翼的6.5kg/57min普通飞行代理在两种库的Top12中复现MN7005 KV230，Top1未命中。其余样本Top1/Top12均未复现参考电机。',
  '', '**以上是型号复现率，不能写成项目真实选型正确率。** 只有1组厂商悬停条件，样本不足；普通飞行时间与悬停不同；故障出现时间是诊断片段而非合格续航；未锁定原桨、串数、电池容量或机架，替代电机也可能合理。当前测试的是结构化数值输入后的选型器，没有调用自然语言Agent。',
  '', '主样本里有大量主动寻求故障帮助的帖子，不能把这些配置都当作成功选型的标准答案。源作者提供的日志和视频链接已保留，但本轮没有下载并独立重算飞行日志，也没有进行实机验证。',
  '', '环境假设：源未公开海拔时使用海拔0m及项目默认气动参数；没有替换为源场地。电池化学体系未明确时使用LiPo假设。具体任务的时间口径和条件见对应记录。',
  '', '## 主样本', '', '| ID | 无人机 / 装机记录 | 用途 | 电机 | 默认库 | 来源 |', '|---|---|---|---|---|---|']
 for r in main:
  lines.append('| '+' | '.join([r['case_id'],r['aircraft'],r['use'],motor(r),'有'if r['coverage']['0']['covered']else'仅全库','[原文]('+r['evidence'][0]['url']+')'])+' |')
 lines+=['','## 交付文件','',f'- index.html：默认显示{len(main)}组主样本，可筛默认库、品牌、用途、状态与7组可运行任务。','- cases.jsonl：119组完整结构化记录，main_sample区分主样本与备选。','- database_catalog.json：本机921条默认库组合及2231条全库组合快照。','- excluded.json：未采用的候选主题及原因。','- sources/：来源缓存、URL、时间和哈希；失败的检索请求保留为采集记录，不作证据。','- runs/、results.json、evaluation_summary.json：实际请求、响应与分层统计。','', '复跑：在rflysim.com目录依次运行tools/external_motor_benchmark/matched_build.py、matched_evaluate.py、matched_report.py。资料采集脚本与人工收录清单同目录；默认复用已有响应。']
 (OUT/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 payload=json.dumps(dict(cases=cases,summary=summary,runs=runs,evaluation=ev),ensure_ascii=False).replace('</',r'<\/')
 template=r'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>库内电机对应的无人机配置</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#172a38;font:15px/1.65 "Segoe UI","Microsoft YaHei",sans-serif}header{background:#142e3d;color:#fff;padding:34px max(24px,calc((100vw - 1380px)/2))}header small{color:#9ec8d3;letter-spacing:2px}h1{font-size:30px;line-height:1.4;margin:10px 0}header p{max-width:980px;color:#d2e3e9;margin:8px 0}main{max-width:1428px;margin:auto;padding:24px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.stat,.panel{background:white;border:1px solid #dbe3e7;border-radius:10px;padding:19px}.stat strong{display:block;font-size:31px;color:#146b78}.stat span{color:#5c6d77}.panel{margin-top:20px}h2{font-size:21px;margin:0 0 12px}.note{background:#fff6df;padding:12px 16px;border-left:4px solid #d4982b;margin:15px 0;color:#634b1c}.small{font-size:13px;color:#647580}a{color:#087687}header a{color:#9de4eb}.filters{display:flex;gap:10px;flex-wrap:wrap}input,select,button{font:inherit;border:1px solid #c8d5db;border-radius:6px;background:white;padding:8px 10px}input{flex:1;min-width:230px}button{cursor:pointer;color:#086674;font-weight:600}button:hover{background:#e7f6f6}label{font-size:13px;color:#506773;display:flex;align-items:center;gap:6px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:1020px}th,td{text-align:left;padding:12px 10px;vertical-align:top;border-bottom:1px solid #e4eaee}th{font-size:13px;color:#57707b;background:#f7fafb;white-space:nowrap}td{font-size:14px}td:first-child{min-width:240px}td:nth-child(3){min-width:220px}.tag{display:inline-block;font-size:12px;border-radius:4px;padding:2px 7px;background:#e8f5ee;color:#24754c;white-space:nowrap}.tag.warn{background:#fff0da;color:#946120}.tag.muted{background:#edf0f4;color:#647280}#count{margin:12px 0;color:#526d78}.links{display:flex;gap:20px;flex-wrap:wrap;margin-top:14px}dialog{border:1px solid #bbcbd3;border-radius:12px;width:min(1080px,94vw);max-height:90vh;padding:24px;color:#172a38}dialog::backdrop{background:#0e2534b0}.close{float:right}blockquote{border-left:3px solid #8eafb9;background:#f4f8fa;padding:12px;margin:12px 0;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f7;padding:12px;font-size:12px}details{margin:12px 0}summary{cursor:pointer;font-weight:600}dialog table{min-width:780px}.facts{overflow-wrap:anywhere}.results{font-size:14px}.results td:first-child{min-width:130px}footer{margin:24px 0;color:#687c86;font-size:13px}@media(max-width:700px){header{padding:24px 18px}h1{font-size:25px}main{padding:14px}.stats{grid-template-columns:repeat(2,1fr)}.stat{padding:13px}.stat strong{font-size:26px}.panel{padding:14px}input{min-width:0;width:100%;flex-basis:100%}select{max-width:100%}.filters{display:grid;grid-template-columns:1fr}label{display:block}label select{width:100%}dialog{padding:16px}}
</style><header><small>数据库 → 电机 → 无人机 / 2026.10.23</small><h1>用你库里的电机，找对应的无人机</h1><p id="intro"></p><p class="small" style="color:#bdd2dc">每组可查看原文、电机型号与KV、用途、库中对应记录，以及可运行任务的实际选型结果。</p><div class="links"><a href="report.md">完整方法与报告</a><a href="cases.jsonl" download>下载结构化记录</a><a href="results.json" download>实际测试响应</a></div></header>
<main><div class="stats" id="stats"></div><section class="panel"><h2>匹配结果与证据口径</h2><p>按品牌、型号和 KV 核对。大小写、空格及常规连接符可规范化；保留 II、V2 等代际。数字绕组后缀与 Falcon 的 V2 别名在详情中说明。混合动力机只对已声明的电机组作覆盖核对。</p><div class="note">已安装或飞过，仍可能选型不合理。主样本包含故障求助记录，不能全部当作正确答案。同一产品不同作者的装机可分别记录；这里统计配置记录，未声称独立机型数量。</div></section>
<section class="panel"><h2>无人机与电机配置</h2><div class="filters"><input id="search" placeholder="搜索机型、用途、电机、KV，例如 MN4014 或 测绘" aria-label="搜索"><label>范围 <select id="scope"><option value="main">实飞 / 官方主样本</option><option value="pending">在建备选</option><option value="all">全部记录</option></select></label><label>数据库 <select id="mode"><option value="9">全部库内匹配</option><option value="0">只看默认实测库匹配</option></select></label><label>品牌 <select id="brand"><option value="">全部品牌</option><option>T-MOTOR</option><option>SunnySky</option><option>EMAX</option></select></label><label>任务 <select id="test"><option value="">全部</option><option value="tested">可运行测试</option><option value="official">厂家 / 官方来源</option></select></label></div><div id="count" aria-live="polite"></div><div class="scroll"><table><thead><tr><th>无人机 / 装机记录</th><th>用途与构型</th><th>匹配的电机组</th><th>库覆盖</th><th>来源状态</th><th>查看</th></tr></thead><tbody id="rows"></tbody></table></div></section>
<section class="panel"><h2>实际测试：7组条件，12次调用</h2><p>只向原选型器传入任务需求，参考电机保留用于评分。每次成功返回12个候选；默认库只测试参考电机已在默认库内的5组，全库测试7组。</p><div class="scroll"><table class="results"><thead><tr><th>输入证据类型</th><th>默认库样本</th><th>默认库 Top1 / Top12 命中</th><th>全库样本</th><th>全库 Top1 / Top12 命中</th></tr></thead><tbody id="scores"></tbody></table></div><div class="note">这些数字是原装电机型号复现结果。唯一明确的厂家悬停样本是 X650（3.2kg / 30min），两种库均未在Top12复现原装电机。其余分别是普通飞行代理或故障诊断片段，不能合成真实选型正确率。</div><p>海拔缺失时使用0m；气动参数沿用项目默认；电池体系未披露时按LiPo假设。没有锁定原机架、桨、串数和容量，因此允许重新设计，替代电机也可能合理。本轮未独立重算源飞行日志、未实机验证、未调用自然语言Agent。</p></section><footer id="footer"></footer></main>
<dialog id="details"><button class="close" id="close">关闭</button><div id="detailbody"></div></dialog><script>const DATA=__PAYLOAD__;
const $=id=>document.getElementById(id), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const label=g=>`${g.brand} ${g.model}${/KV\s*\d+/i.test(g.model)?'':' KV'+g.kv}`;
const s=DATA.summary;
$('intro').textContent=`已整理${s.main_cases}组有实飞记录或官方整机资料的配置，全部匹配全库；其中${s.main_default_covered}组也匹配默认实测库。另列${s.pending_cases}组在建备选。`;
$('stats').innerHTML=[[s.main_cases,'主样本：实飞 / 官方配置'],[s.main_default_covered,'主样本匹配默认实测库'],[s.main_motor_identities,'主样本主要电机型号 + KV'],[s.test_cases,'有条件实际运行的任务']].map(([n,t])=>`<div class="stat"><strong>${n}</strong><span>${t}</span></div>`).join('');
function render(){let q=$('search').value.trim().toLowerCase(),mode=$('mode').value,scope=$('scope').value;let rows=DATA.cases.filter(r=>(scope==='all'||(scope==='main'?r.main_sample:!r.main_sample))&&r.coverage[mode].covered&&(!$('brand').value||r.motor_groups.some(g=>g.brand===$('brand').value))&&(!$('test').value||($('test').value==='tested'?r.evaluation:r.owner==='manufacturer'||r.owner==='PX4'))&&(!q||[r.aircraft,r.use,r.form,r.source_title,r.owner,r.case_id,...r.motor_groups.map(label)].join(' ').toLowerCase().includes(q)));
$('count').textContent=`显示 ${rows.length} 组配置记录 · 主样本 ${s.main_cases} 组 · 在建备选 ${s.pending_cases} 组`;
$('rows').innerHTML=rows.map(r=>`<tr><td><strong>${esc(r.aircraft)}</strong><div class="small">${r.case_id} · ${esc(r.owner)}</div></td><td>${esc(r.use)}<div class="small">${esc(r.form)}</div></td><td>${r.motor_groups.map(g=>esc(label(g))).join('<br>')}<div class="small">${r.motor_count?'已匹配组 '+r.motor_count+' 个电机':'数量未可靠公开'}</div></td><td><span class="tag ${r.coverage['0'].covered?'':'warn'}">${r.coverage['0'].covered?'默认库 + 全库':'仅全库'}</span></td><td>${esc(r.status)}${r.evaluation?'<div class="tag muted">'+esc(r.evaluation.tier)+'</div>':''}</td><td><button data-case="${r.case_id}">证据 / 测试</button></td></tr>`).join('');
}
for(let id of ['search','scope','mode','brand','test'])$(id).addEventListener(id==='search'?'input':'change',render);
$('rows').addEventListener('click',e=>{let b=e.target.closest('[data-case]');if(b)showCase(b.dataset.case)});
function showCase(id){let r=DATA.cases.find(x=>x.case_id===id);if(!r)return;let runs=DATA.runs.filter(x=>x.case_id===id);let h=`<div class="small">${r.case_id}</div><h2>${esc(r.aircraft)}</h2><p>${esc(r.use)} · ${esc(r.form)}<br>${esc(r.status)}</p><p><strong>${r.motor_groups.map(g=>esc(label(g))).join(' + ')}</strong><br>${esc(r.matched_role)}</p><h3>电机证据原文</h3>`;
h+=r.evidence.map(e=>`<blockquote>${esc(e.quote)}<div><a target="_blank" rel="noopener" href="${esc(e.url)}">打开来源原文</a></div></blockquote>`).join('');
h+=`<h3>库中对应记录</h3><p>默认库：${r.coverage['0'].covered?'匹配':'不匹配 / 有电机组缺失'}；全库：匹配。</p><details><summary>查看型号、电压和桨组合</summary><pre>${esc(JSON.stringify(r.coverage,null,2))}</pre></details><p class="small">${r.matching_notes.map(esc).join('<br>')}</p>`;
if(r.evaluation)h+=`<h3>这组怎样测试</h3><p>${esc(r.evaluation.basis)}</p><p>${r.evaluation.axes}轴 × ${r.evaluation.props_per_axis}桨/轴；起飞重量 ${r.evaluation.weight_kg} kg；输入时长 ${r.evaluation.time_min} min。</p>`;
else h+='<p>重量、时间或构型条件不足，或类型不适用于本轮选型测试；保留匹配记录，不臆填条件。</p>';
for(let run of runs){h+=`<h3>${run.mode===0?'默认实测库':'全库'}实际结果</h3><p>候选 ${run.returned_candidates} 个；Top1 ${run.top1_exact_motor?'命中':'未命中'}；Top12 ${run.topk_exact_motor?'命中':'未命中'}。模型内部约束${run.top1_model_checks_pass?'通过':'未通过'}，不等于独立正确率。</p><div class="scroll"><table><thead><tr><th>名次</th><th>候选电机</th><th>桨</th><th>预测悬停</th></tr></thead><tbody>${(run.response?.candidates||[]).map((c,i)=>`<tr><td>${i+1}</td><td>${esc(label(c.motor))}</td><td>${esc(c.propeller.model)}</td><td>${c.aircraft.hover_time_min} min</td></tr>`).join('')}</tbody></table></div><details><summary>输入假设、请求与完整响应</summary><pre>${esc(JSON.stringify(run,null,2))}</pre></details>`}
h+='<details><summary>公开重量、电池、桨与时间的原文片段</summary><div class="facts">'+r.published_facts.map(f=>`<blockquote>${esc(f)}</blockquote>`).join('')+'</div></details><details><summary>完整来源文字与合并主题</summary><pre>'+esc(JSON.stringify({posts:r.source_posts,related_topics:r.related_topics},null,2))+'</pre></details>';
$('detailbody').innerHTML=h;if(!$('details').open)$('details').showModal();history.replaceState(null,'','#'+id)}
$('close').onclick=()=>$('details').close();
let tiers=['厂家悬停条件','正常飞行航时代理','有故障的飞行航时代理','故障诊断悬停片段','故障诊断飞行片段'];$('scores').innerHTML=tiers.map(t=>{let a=DATA.evaluation.by_mode_and_tier['0/'+t],b=DATA.evaluation.by_mode_and_tier['9/'+t];return `<tr><td>${t}</td><td>${a.n}</td><td>${a.top1} / ${a.top12}</td><td>${b.n}</td><td>${b.top1} / ${b.top12}</td></tr>`}).join('');
$('footer').textContent=`保守去重后的配置记录，含故障求助偏差。读取社区主题 ${s.forum_topics_fetched} 个；纳入主题 ${s.source_topics_included} 个。源未公开的字段保持缺失。`;
render();if(location.hash.startsWith('#DBM-'))showCase(location.hash.slice(1));
</script></html>'''
 (OUT/'index.html').write_text(template.replace('__PAYLOAD__',payload),encoding='utf-8')
 print(json.dumps(dict(main_samples=len(main),pending=summary['pending_cases'],default_main=summary['main_default_covered'],html_bytes=(OUT/'index.html').stat().st_size),ensure_ascii=False))
if __name__=='__main__':main()
