"""Render the saved original/Agent forward evaluation without re-running calculations."""
import json,html
from pathlib import Path
from functools import lru_cache
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-db-matched-20261023'
LABELS={'balanced':'均衡','endurance':'续航优先','value':'性价比'}
def esc(s):return html.escape(str(s))
@lru_cache()
def data():
 p=OUT/'agent/forward-comparison.json'
 return json.loads(p.read_text(encoding='utf8'))if p.exists()else None
def span(items,key,suffix='',digits=1):
 vals=[x['metrics'][key]for x in items if x['metrics'].get('success')and x['metrics'].get(key)is not None]
 if not vals:return '—'
 lo,hi=min(vals),max(vals);fmt=lambda v:f'{v:.{digits}f}'
 return (fmt(lo)if lo==hi else fmt(lo)+'–'+fmt(hi))+suffix
def mini(items):
 return f'<b>{span(items,"hover_time_min"," min")}</b><small>悬停电流 {span(items,"current_a"," A")}<br>悬停电功率 {span(items,"hover_electrical_power_w"," W")}<br>推重比 {span(items,"thrust_ratio","",2)}<br>悬停油门 {span(items,"hover_throttle_pct"," %")}</small>'
def forward_overview():
 d=data()
 if not d:return ''
 s=d['summary']
 text=f'<section id="forward-performance" style="margin:20px 0"><h2>原配置预测时间与性能：用同一个正向模型对比</h2><p>实际调用项目 EnduranceEval.php：{s["unique_forward_calls"]} 个不同输入，覆盖 7 条原机记录与 21 套 Agent 方案。下表新增悬停时间、电流、电功率、推重比和油门；电功率为评估器输出的悬停电池端电压 × 总电流。</p><p class="notice"><b>原参数可匹配 {s["source_parameter_cases"]} 条；只能换用库内替代桨估算 {s["substitute_prop_cases"]} 条；无法计算 {s["unavailable_cases"]} 条。</b>替代桨范围是不同桨组合的最小/最大预测值，不是原桨预测或置信区间。{s["detailed_curve_results"]}/{s["successful_results"]} 个成功结果匹配到详细实测点，本轮正向结果均使用公式估算，不能当作实测性能。</p><p>原机和 Agent 使用各自电池、桨及机架尺寸，因此时间更长并不自动代表动力效率更高。所有案例统一海拔 0m、25℃、外形系数 2.4、机载附加电流 0.6A，其余按项目默认模型；未公开的电池质量按模型估计，X650 使用来源的 1.2kg。</p><div class="scroll"><table id="forward-table"><thead><tr><th>案例 / 原公开条件</th><th>原配置预测 / 替代桨参考</th><th>Agent：均衡，正向复算</th><th>Agent：续航优先，正向复算</th><th>Agent：性价比，正向复算</th></tr></thead><tbody>'
 for r in d['rows']:
  sp=r['source_spec'];t=r['source_condition'];cid=r['case_id'];mode=r['original_mode']
  text+=f'<tr><td><a href="#{cid}">{cid}</a><small>公开时间 {t["time_min"]} min · {esc(t["tier"])}<br>原电池 {sp["cells"]}S · {str(sp["capacity"])+"mAh"if sp["capacity"]else"2×40Ah，口径待确认"}<br>原桨 {esc(sp["prop"])}</small></td><td>'
  if mode=='unavailable':text+='<b>无法计算原配置</b><small>原机 12S，库内仅 13S；容量口径不明。</small>'
  else:
   text+=('<small><b>原桨不在库，以下仅为替代桨估算</b></small>'if mode=='substitute_prop_range'else'<small><b>按原声明参数匹配</b></small>')+mini(r['original'])
   if cid=='DBM-073':text+='<small>桨品牌及 Antigravity 同代曲线未确认。</small>'
  text+='</td>'
  for a in r['agent']:
   m=a['metrics'];c=a['candidate'];text+='<td>'+mini([a])+f'<small>电池 {m.get("battery_cells","—")}S · {m.get("battery_capacity_mah","—")}mAh<br>机架 {c["aircraft"]["frame_mm"]}mm · {esc(c["propeller"]["model"])}</small>'
   if m.get('safety_warnings'):text+='<small class="no"><b>安全提示：</b>'+esc('；'.join(m['safety_warnings']))+'</small>'
   text+='</td>'
  text+='</tr>'
 text+=f'</tbody></table></div><p><b>正向复算新增安全提示：{s["agent_safety_warning_designs"]}/21 套 Agent 方案。</b>DBM-020 均衡方案的模型悬停油门为 81.5%，超过正向模型 80% 提示线。先前“全部通过”仅指选型器的四项内部检查，未包含此项。各条原始预测、普通飞行参考值、估算航程和警告在下方详情中保留。</p><p><a href="agent/forward-comparison.json">下载正向评估汇总</a> · 替代桨原始输入及全部响应均可在案例详情中查看。</p></section>'
 return text
def forward_detail(cid):
 d=data()
 if not d:return ''
 r=next((x for x in d['rows']if x['case_id']==cid),None)
 if not r:return ''
 text='<h3>原配置的预测性能与正向复算</h3><p>'+esc(r['source_spec']['note'])+'</p><blockquote>'+esc(r['source_spec']['quote'])+'</blockquote><p><a target="_blank" rel="noopener" href="'+esc(r['source_url'])+'">查看原参数来源</a></p>'
 allitems=[('原配置'if r['original_mode']=='source_parameters'else'替代桨估算',x)for x in r['original']]+[('Agent '+LABELS[x['profile']],x)for x in r['agent']]
 if not r['original']:text+='<p><b>原配置预测时间：缺失。</b>原因见上方，不使用 13S 曲线替代原机 12S。</p>'
 text+='<div class="scroll"><table><thead><tr><th>计算对象</th><th>电机 / 桨 / 电池</th><th>预测悬停</th><th>总电流 / 电功率</th><th>推重比 / 悬停油门</th><th>模型提示 / 原始响应</th></tr></thead><tbody>'
 for label,x in allitems:
  raw=json.loads((OUT/x['artifact']).read_text(encoding='utf8'));p=raw['request'];m=x['metrics']
  if not m.get('success'):text+=f'<tr><td>{esc(label)}</td><td colspan="5">{esc(m.get("error"))}</td></tr>';continue
  text+=f'<tr><td>{esc(label)}</td><td>{esc(p["brand"])} {esc(p["model"])}<small>{esc(p["prop"])} · {p["voltage"]}S/{p["battery_capacity"]}mAh<br>机架 {p["frame_size_mm"]or"模型估计"} mm · {p["weight"]}kg</small></td><td>{m["hover_time_min"]} min<small>模型普通飞行参考 {m["normal_time_min"]} min<br>最大速度 {m["max_speed_ms"]}m/s<br>估算航程 {m["estimated_range_km"]}km</small></td><td>{m["current_a"]} A<br>{m["hover_electrical_power_w"]} W</td><td>{m["thrust_ratio"]}<br>{m["hover_throttle_pct"]}%</td><td>{esc("；".join(m["warnings"])or"无")}<br><a href="{esc(x["artifact"])}">完整输入/响应</a></td></tr>'
 text+='</tbody></table></div><p class="muted">普通飞行参考、速度和航程为模型估计，未输入原机航线、风场或任务速度；不是原任务的验证结果。原电调型号只保留在来源中，评估器使用库内组合的电调参数，不能复现控制器故障或温升过程。</p>'
 return text
