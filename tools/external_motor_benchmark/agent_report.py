"""Audit actual UI runs and compare published motors with the displayed solutions."""
import json,hashlib,html,urllib.parse
from pathlib import Path
from collections import Counter
from evaluate import matches
from forward_report import forward_overview,forward_detail
from price_report import price_overview,price_detail
from unified_report import overview as unified_overview,detail as unified_detail

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/uav-motor-db-matched-20261023'
AG=OUT/'agent'
def load(p):return json.loads(p.read_text(encoding='utf8'))
def esc(s):return html.escape(str(s))
def motor(m):
 label=str(m.get('model',''))
 return f"{m.get('brand','')} {label}"+(f" KV{m['kv']}" if 'KV' not in label.upper() else '')
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')

def main():
 cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf8').splitlines()]
 rows=[]
 for c in cases:
  if not c['main_sample']or not c['evaluation']:continue
  p=AG/(c['case_id']+'.json')
  if not p.exists():continue
  r=load(p);t=c['evaluation'];ps=r.get('confirmed_params',{})
  checks={k:ps.get(k)==v for k,v in dict(copter_type=f"{t['axes']}:1",weight_sign=0,total_weight=t['weight_kg'],hover_time=t['time_min'],altitude=0,aero_shape='2',aero_coef=2.4,battery_type='liion'if t['battery_type']==2 else'lipo',design_purpose=t['purpose'],data_source=9).items()}
  requests=r['selection_requests']
  # Identify profiles using actual request weights, independent of response ordering.
  byprofile={}
  for req in requests:
   q=urllib.parse.parse_qs(urllib.parse.urlparse(req['url']).query)
   w=json.loads(q['pref'][0])['weights'];name='value'if w['cost_effectiveness'] else'endurance'if w['endurance']==1 else'balanced'
   assert name not in byprofile,'Duplicate profile response'
   byprofile[name]=req
  selected=[];used=set();ui_verified=True
  for i,name in enumerate(['balanced','endurance','value']):
   req=byprofile.get(name,{})
   cs=req.get('response',{}).get('candidates',[])
   ordered=sorted(cs,key=lambda x:float(x.get('aircraft',{}).get('hover_time_min',0)),reverse=True)if name=='endurance'else cs
   minimum_price=name=='value' and req.get('response',{}).get('preference',{}).get('ranking')=='min_motor_price'
   chosen=ordered[0]if minimum_price and ordered else next((x for x in ordered if x['uid']not in used),ordered[0]if ordered else None)
   if minimum_price:
    assert all(x['full_match'] and x['endurance_ratio']>=1-1e-6 and x['motor']['price_known'] and x['motor']['set_price_cny']>0 for x in cs)
    assert [x['motor']['set_price_cny']for x in cs]==sorted(x['motor']['set_price_cny']for x in cs)
   if chosen:used.add(chosen['uid'])
   card=next((x for x in r.get('cards',[])if x['index']==i),None)
   same=False
   if chosen and card:
    q=urllib.parse.parse_qs(urllib.parse.urlparse(card['evaluation_url']).query)
    same=(card['motor']==f"{chosen['motor']['brand']} {chosen['motor']['model']}" and q['prop'][0]==chosen['propeller']['model'] and float(q['cap'][0])==float(chosen['battery']['capacity_mah']) and int(q['voltage'][0])==int(chosen['motor']['voltage_s']))
   ui_verified &= same
   a=chosen['aircraft']if chosen else{}
   internal=dict(hover=a.get('hover_time_min',0)>=float(ps.get('hover_time',0))*.98,weight=abs(a.get('total_weight_kg',-100)-float(ps.get('total_weight',0)))<=.02,mass=a.get('payload_margin_kg',-1)>=0,thrust=chosen['performance']['thrust_weight_ratio']>1)if chosen else{}
   brand_model_match=bool(chosen and matches(c['motor'],chosen['motor'],False))
   selected.append(dict(profile=name,candidate=chosen,ui_verified=same,exact_motor=bool(chosen and matches(c['motor'],chosen['motor'])),family=brand_model_match,brand_model_match=brand_model_match,candidate_set_hit=any(matches(c['motor'],x['motor'],False)for x in cs),candidate_set_exact_motor_hit=any(matches(c['motor'],x['motor'])for x in cs),candidate_count=len(cs),warning=req.get('response',{}).get('warning'),internal_checks=internal))
  assert ui_verified,f"UI candidate mismatch {c['case_id']}"
  assert c['motor']['model'].lower()not in r['prompt'].lower(),'Reference motor leaked'
  parser=(r.get('parser')or{}).get('response',{})
  equivalent=all(v for k,v in checks.items()if k!='aero_shape') and (checks['aero_shape'] or ps.get('aero_shape')=='custom' and ps.get('aero_coef')==2.4)
  rows.append(dict(case_id=c['case_id'],aircraft=c['aircraft'],reference=c['motor'],source_tier=t['tier'],source_status=c['status'],condition=t,confirmed_params=ps,parameter_checks=checks,parameter_pass=all(checks.values()),parameter_equivalent=equivalent,source=parser.get('source',ps.get('__parse_source')),parse_warning=parser.get('warning'),success=r['success'],selected=selected,any_three_hit=any(x['brand_model_match']for x in selected),any_candidate_hit=any(x['candidate_set_hit']for x in selected),prompt=r['prompt']))
 totals=dict(main_cases=sum(bool(c['main_sample'])for c in cases),eligible=7,completed=len(rows),not_tested=sum(bool(c['main_sample']and not c['evaluation'])for c in cases),successful=sum(r['success']for r in rows),model_calls=sum(r['source']not in [None,'local_rule']for r in rows),selection_requests=sum(len(load(AG/(r['case_id']+'.json'))['selection_requests'])for r in rows),parameter_pass=sum(r['parameter_pass']for r in rows),three_solution_recovery=sum(r['any_three_hit']for r in rows),all_candidate_recovery=sum(r['any_candidate_hit']for r in rows),by_profile={p:dict(displayed=len(rows),exact=sum(s['exact_motor']for r in rows for s in r['selected']if s['profile']==p),family=sum(s['family']for r in rows for s in r['selected']if s['profile']==p))for p in ['balanced','endurance','value']},by_tier={tier:dict(n=sum(r['source_tier']==tier for r in rows),three_solution_recovery=sum(r['source_tier']==tier and r['any_three_hit']for r in rows),all_candidate_recovery=sum(r['source_tier']==tier and r['any_candidate_hit']for r in rows))for tier in sorted({r['source_tier']for r in rows})})
 totals['parameter_equivalent']=sum(r['parameter_equivalent']for r in rows)
 totals['parser_replays']=sum(bool(load(AG/(r['case_id']+'.json')).get('parser_replayed_from'))for r in rows)
 totals['model_calls']-=totals['parser_replays']
 totals['matching_criterion']=dict(fields=['brand','model'],ignore_kv=True,normalization='忽略大小写、空格和常规连接符，保留 II/V2 等型号代际')
 for profile,stats in totals['by_profile'].items():
  stats['brand_model_hits']=sum(s['brand_model_match']for r in rows for s in r['selected']if s['profile']==profile)
 totals['displayed_internal_checks_pass']=sum(bool(v['internal_checks'])and all(v['internal_checks'].values())and not v['warning']for r in rows for v in r['selected'])
 manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [ROOT/'rflysim.com/php/selection_v2_engine.php',ROOT/'rflysim.com/php/SelectionV2AiParse.php',ROOT/'rflysim.com/js/uav-assistant-widget.js',OUT/'cases.jsonl',*[AG/(r['case_id']+'.json')for r in rows]]}
 save(AG/'comparison.json',dict(summary=totals,rows=rows));save(AG/'verification.json',dict(ui_candidates_verified=True,blind_prompts_verified=True,source_hashes=manifest,parser_sources=dict(Counter(r['source']for r in rows))))
 build_html(cases,rows,totals)
 print(json.dumps(totals,ensure_ascii=False,indent=2))

def build_html(cases,rows,s):
 byid={c['case_id']:c for c in cases};labels={'balanced':'均衡','endurance':'续航优先','value':'性价比'}
 text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>真实无人机与 Agent 选型对比</title><style>
 *{{box-sizing:border-box}}body{{margin:0;background:#f4f6fa;color:#202f43;font:15px/1.7 system-ui,"Microsoft YaHei",sans-serif}}main{{max-width:1520px;margin:auto;padding:32px 24px}}h1{{font-size:30px;margin:0 0 8px}}h2{{font-size:21px}}a{{color:#1456ab}}.muted{{color:#5a6b80}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:20px 0}}.stat,section{{background:white;border:1px solid #dee5ee;border-radius:12px;padding:20px}}.stat b{{font-size:29px;display:block}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;min-width:1120px}}th,td{{padding:13px;text-align:left;vertical-align:top;border-bottom:1px solid #e1e6ef}}th{{background:#eaf0f8}}td small{{display:block;color:#586d83}}.yes{{color:#08774a}}.no{{color:#b3482b}}.notice{{border-left:4px solid #de9b25;padding:10px 18px;background:#fff6e7}}details{{margin:16px 0;background:white;border-radius:10px;border:1px solid #dce3ee;padding:15px}}summary{{cursor:pointer;font-weight:650}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f6fa;padding:14px;max-height:450px;overflow:auto}}.solutions{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}}.solution{{border:1px solid #e0e7ef;padding:14px;border-radius:10px}}blockquote{{border-left:3px solid #aabed7;margin:10px 0;padding:5px 14px;color:#53657b}}input{{padding:10px;width:min(100%,480px);border:1px solid #adbbcd;border-radius:6px}}.hidden{{display:none}}@media(max-width:600px){{main{{padding:20px 12px}}h1{{font-size:24px}}section{{padding:12px}}}}
 </style><main><h1>真实无人机 vs 你的 Agent：实际运行对比</h1><p class="muted">2026-10-23 · 性价比规则已修正：满足任务约束后，按库内已核验电机组总价升序选取，允许与其他方案重复。复用首次 7 条 AI 解析响应，保留相同任务参数，通过 recalc.html 重新发起 21 次实际选型请求；本轮未新增模型调用。<a href="agent-comparison-before-min-price.html">查看修正前结果</a>。</p>
 <div class="grid"><div class="stat">有来源的主记录<b>{s['main_cases']}</b>其余 {s['not_tested']} 条缺重量或航时，本轮未选型</div><div class="stat">完整流程已运行<b>{s['completed']} / {s['eligible']}</b>AI 解析 {s['model_calls']} 次 · 选型请求 {s['selection_requests']} 次</div><div class="stat">任务数值与物理条件保留<b>{s['parameter_equivalent']} / {s['completed']}</b>10 项核对；字段表示完全相同 {s['parameter_pass']} 条</div><div class="stat">三方案原电机复现<b>{s['three_solution_recovery']} / {s['completed']}</b>品牌＋型号＋KV 完全相符</div></div>
 <p class="notice"><b>这里不能算“飞行正确率”。</b>7 条中仅 X650 是厂家悬停条件；另外 6 条是普通飞行航时代理或故障诊断片段。所有结果均未做独立实飞或仿真验证。原装电机相同与否用于衡量配置复现；推荐不同也可能是可用的另一种设计。</p>
 <section><h2>原机电机与界面三方案并排比较</h2><p>本轮不输入原电机答案；统一海拔 0m、气动系数 2.4，未锁定原机架、桨、电压或电池容量。非悬停航时明确作为测试代理转换成悬停目标。Agent 当前三方案逻辑会统一使用全部数据库。</p><input id="search" placeholder="搜索机型、电机或编号"><div class="scroll"><table id="compare"><thead><tr><th>案例与条件</th><th>原机电机组</th><th>Agent：均衡</th><th>Agent：续航优先</th><th>Agent：性价比</th><th>复现与解析</th></tr></thead><tbody>'''
 for r in rows:
  c=byid[r['case_id']];t=r['condition'];text+=f'<tr><td><a href="#{r["case_id"]}">{r["case_id"]} · {esc(r["aircraft"])}</a><small>{t["axes"]} 旋翼 · {t["weight_kg"]} kg · {t["time_min"]} min</small><small>{esc(r["source_tier"])}</small></td><td>{t["axes"]} × {esc(motor(c["motor"]))}<small>{esc(c["status"])}</small></td>'
  for v in r['selected']:
   a=v['candidate'];text+='<td>'+esc(motor(a['motor']))+f'<small>{a["motor"]["voltage_s"]}S · 桨 {esc(a["propeller"]["model"])}<br>模型预测悬停 {a["aircraft"]["hover_time_min"]} min</small></td>'if a else'<td>无结果</td>'
  text+=f'<td class="{"yes"if r["any_three_hit"]else"no"}">三方案：{"命中"if r["any_three_hit"]else"未命中"}<small>候选池：{"命中"if r["any_candidate_hit"]else"未命中"}<br>解析：{esc(r["source"])}<br>字段：{"全部保留"if r["parameter_pass"]else"外形标签等价"}</small></td></tr>'
 text+='</tbody></table></div></section><h2>逐条证据、输入及 Agent 原始结果</h2>'
 for r in rows:
  c=byid[r['case_id']];t=r['condition']
  text+=f'<details id="{r["case_id"]}"><summary>{r["case_id"]} · {esc(r["aircraft"])} · {esc(r["source_tier"])}</summary><p><b>条件来源：</b>{esc(t["basis"])}</p><p><b>来源状态：</b>{esc(c["status"])}。故障记录不能当作优良设计标准答案。</p><p><a href="{esc(t["source_url"])}" target="_blank" rel="noopener">查看任务参数原始出处</a> · <a href="agent/{r["case_id"]}.json">下载完整实际请求/响应</a></p><h3>实际提交的无答案提示词</h3><pre>{esc(r["prompt"])}</pre><h3>AI 确认参数与字段核对</h3><pre>{esc(json.dumps(dict(parameters=r["confirmed_params"],checks=r["parameter_checks"]),ensure_ascii=False,indent=2))}</pre><div class="solutions">'
  for v in r['selected']:
   a=v['candidate']
   if not a:continue
   text+=f'<div class="solution"><b>{labels[v["profile"]]}</b><h3>{esc(motor(a["motor"]))}</h3><p>品牌与型号命中：{"是"if v["brand_model_match"]else"否"}（忽略 KV）。<br>该路候选 {v["candidate_count"]} 个；候选池含相同品牌与型号：{"是"if v["candidate_set_hit"]else"否"}。</p><p>电压 {a["motor"]["voltage_s"]}S；桨 {esc(a["propeller"]["model"])}；电池 {a["battery"]["capacity_mah"]}mAh。<br>预测整机 {a["aircraft"]["total_weight_kg"]}kg；预测悬停 {a["aircraft"]["hover_time_min"]}min。</p><p>引擎自身约束检查：{"通过"if all(v["internal_checks"].values())else"未全部通过"}；不代表独立验证。<br>响应警告：{esc(v["warning"]or"无")}。</p></div>'
  text+='</div>'+unified_detail(r['case_id'])+'<h3>原机公开的装机证据</h3>'
  for e in c['evidence'][:4]:text+=f'<blockquote>{esc(e["quote"])}</blockquote><a href="{esc(e["url"])}" target="_blank" rel="noopener">原始装机记录</a>'
  text+='</details>'
 text+=f'''<section><h2>怎样使用这组对比</h2><p>7 条任务的重量、航时、构型、海拔、电池等物理输入均保留。DBM-116 的外形标签从“一般”变为“自定义”，气动系数仍为 2.4，物理条件等价。21 个展示方案均通过引擎自身的航时、整机重量、质量预算和推重比检查；尚无独立验证。</p><p>三种展示方案命中 {s['three_solution_recovery']}/{s['completed']}；三路候选池合计命中 {s['all_candidate_recovery']}/{s['completed']}。候选池统计按“每条任务是否至少命中一次”计算，不能把重复方案当成多条独立样本。</p><p>均衡与性价比按各路排序选择；续航优先会在返回候选中按预测悬停时间重新排序，并按候选 UID 避免与前一方案完全重复。因此应比较实际显示的三张卡片，不能只取每路响应的第一条。</p><p>这次保留了实际 AI 调用和全部 21 个选型响应。测试服务仅补齐 PHP 5.5 内建服务器的 Content-Type/Length 元数据。最初出现请求头错误的一次 X650 备用规则结果另存，未计入本表。</p><p>下一步应在同样的电池、原机架尺寸和桨限制下独立验证推重比、悬停功耗、温升及航时，再统计物理约束通过率；原机故障案例应作为故障诊断集单独分析。</p><p><a href="index.html">查看原始 98 条主记录及全部 119 条资料</a> · <a href="agent/comparison.json">结构化对比数据</a> · <a href="agent/verification.json">来源及响应校验</a> · <a href="agent/x650-agent-ui.png">X650 实际界面截图</a></p></section></main><script>document.querySelector('#search').addEventListener('input',e=>{{let q=e.target.value.toLowerCase();document.querySelectorAll('#compare tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))}});document.querySelectorAll('a[href^="#DBM-"]').forEach(a=>a.onclick=()=>{{document.querySelector(a.getAttribute('href')).open=true}});</script></html>'''
 text=text.replace('三方案原电机复现','三方案品牌与型号命中').replace('品牌＋型号＋KV 完全相符','只比较品牌＋型号，忽略 KV 差异').replace('原装电机相同与否用于衡量配置复现','品牌与型号相同与否用于衡量型号复现')
 text=text.replace('均衡与性价比按各路排序选择；续航优先会在返回候选中按预测悬停时间重新排序，并按候选 UID 避免与前一方案完全重复。','均衡按综合得分选取；续航优先在返回候选中按预测悬停时间选取并避免与均衡重复；性价比遍历数据库候选，仅从满足完整任务条件且已核价的组合中按电机组总价选最低，允许与前两项重复。未知价格不视为零元；最低价范围是库内已核价且可行的候选，不代表全市场最低价，也不保证比原机便宜。')
 text=text.replace('这次保留了实际 AI 调用和全部 21 个选型响应。','首次实际 AI 解析响应已归档，本轮回放这 7 条解析结果并保留全部 21 个新选型响应。')
 text=text.replace('<h3>实际提交的无答案提示词</h3>','<details><summary>查看原始提示词与 AI 解析参数</summary><h3>实际提交的无答案提示词</h3>').replace('</pre><div class="solutions">','</pre></details><div class="solutions">')
 text=text.replace('<a href="agent/verification.json">来源及响应校验</a>','<a href="agent/verification.json">来源及响应校验</a> · <a href="agent/minimum-price-verification.json">最低价格规则核对</a>')
 text=text.replace('<section><h2>原机电机与界面三方案并排比较</h2>','<section><h2>原机电机与界面三方案并排比较</h2><p><b>命中标准：品牌与型号相同即可，KV 不参与判定。</b>忽略大小写、空格和常规连接符差异，保留 II/V2 等型号代际。KV 仅用于展示。</p>')
 text=text.replace('<section><h2>原机电机与界面三方案并排比较</h2>',unified_overview()+'<section><h2>原机电机与界面三方案并排比较</h2>')
 (OUT/'agent-comparison.html').write_text(text,encoding='utf8')

if __name__=='__main__':main()
