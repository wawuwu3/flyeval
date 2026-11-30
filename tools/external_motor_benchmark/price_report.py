"""Render motor-only prices and deltas for the saved designs."""
import json,html
from pathlib import Path
from functools import lru_cache
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-db-matched-20261023'
LABELS={'balanced':'均衡','endurance':'续航优先','value':'性价比'}
def esc(v):return html.escape(str(v))
@lru_cache()
def data():
 p=OUT/'agent/price-comparison.json'
 return json.loads(p.read_text(encoding='utf8'))if p.exists()else None
def yen(v):return '待核价'if v is None else f'¥{v:,.2f}'
def motor(q):
 m=q['motor'];label=m['model'];return f'{m["brand"]} {label}'+(f' KV{m["kv"]}'if 'KV'not in label.upper()else'')
def price_cell(q,delta=False):
 text='<small>'+esc(motor(q))+'</small>'
 if not q['known']:return text+'<b>待核价</b><small>未按 0 元计入，无法计算价差。</small>'
 text+=f'<b>{yen(q["set_price_cny"])}</b><small>{q["motor_count"]} 只 × {yen(q["unit_price_cny"])}/只'
 if q['pack_count']>1:text+=f'<br>商品 {q["amount"]} {q["currency"]}/{q["pack_count"]}只装'
 elif q['currency']!='CNY':text+=f'<br>原币 {q["amount"]} {q["currency"]}/只'
 text+='</small>'
 if q.get('selection_time_set_price_cny') is not None and abs(q['selection_time_set_price_cny']-q['set_price_cny'])>.01:
  text+='<small>选型时库内整组价 '+yen(q['selection_time_set_price_cny'])+'；此表按统一汇率估值。</small>'
 if delta:
  v=q['delta_vs_original_cny']
  if v is None:text+='<small>原机待核价，价差无法计算。</small>'
  else:text+=f'<small class="{"no"if v>0 else"yes"}">较原机 {"+"if v>=0 else"−"}{yen(abs(v))}（{q["delta_vs_original_pct"]:+.2f}%）</small>'
 text+=f'<small><a href="{esc(q["source_url"])}" target="_blank" rel="noopener">{esc(q["source_name"])}</a><br>报价记录 {esc(q["checked_at"])}</small>'
 if '代际须'in q.get('note',''):text+='<small>官网含 Antigravity 系列名，采购代际待核对。</small>'
 return text
def price_overview():
 d=data()
 if not d:return ''
 s=d['summary']
 text=f'<section id="motor-prices" style="margin:20px 0"><h2>原机电机组价格 vs 你的三个选择</h2><p><b>价格范围：仅电机组参考采购价。</b>本表用电机单价和电机数量计算整组金额及相对原机价差，不是整架无人机或整套动力系统总价；不含电调、桨、电池、机架、运费和税费。原机当年购买实付未公开。</p><p>原机有价 {s["original_known"]}/{s["cases"]} 条；Agent 方案有价 {s["agent_known"]}/{s["agent_total"]} 套；{s["comparable_pairs"]} 对可计算价差。按已保存的项目价格记录和公开商品证据补价，保留各报价日期；外币统一按 {s["fx_reference_date"]} 参考汇率折算为人民币。待核价保留缺失，不按 0 元计算。</p><p class="notice"><b>性价比已按最低电机组价格重新选型：</b>只比较库内已核价且满足完整任务条件的候选，价格为第一排序项；不为避免重复而改选更贵的方案。这里的最低价是电机组价格。表中原机及其他方案的公开补充报价不一定属于选型时的已核价候选。MN4004 官网 899 元为2只装，已按单只449.50元拆分；官网 Antigravity 系列名与库内基础标签差异逐项注明。</p><div class="scroll"><table id="price-table"><thead><tr><th>案例</th><th>原机电机组参考价</th><th>Agent：均衡</th><th>Agent：续航优先</th><th>Agent：性价比（最低电机价）</th></tr></thead><tbody>'
 for r in d['rows']:
  text+=f'<tr><td><a href="#{r["case_id"]}">{r["case_id"]}</a><small>{esc(r["aircraft"])}</small></td><td>'+price_cell(r['original'])+'</td>'
  for q in r['agent']:text+='<td>'+price_cell(q,True)+'</td>'
  text+='</tr>'
 text+='</tbody></table></div><p><a href="agent/price-comparison.json">结构化价格对比</a> · <a href="agent/price-reviewed-quotes.json">公开商品报价与包装数量核对</a> · <a href="agent/price-exchange-rate.json">采用的参考汇率</a> · <a href="agent/price-verification.json">价格证据校验</a></p></section>'
 return text
def price_detail(cid):
 d=data()
 if not d:return ''
 r=next((x for x in d['rows']if x['case_id']==cid),None)
 if not r:return ''
 text='<h3>原机与三方案的电机组价格、价差及来源</h3><div class="solutions">'
 for label,q in [('原机',r['original'])]+[(LABELS[q['profile']],q)for q in r['agent']]:
  text+=f'<div class="solution"><h4>{label}</h4>'+price_cell(q,label!='原机')
  if q['known']:
   text+='<p>'+esc(q.get('note',''))+'</p>'
   if q['currency']!='CNY':text+=f'<p>1 {esc(q["currency"])} ≈ {float(q["fx_cny_per_original_unit"]):.6f} CNY，参考日期 {q["fx_date"]}。整组价按包装报价折算后计算，可能与显示单价相乘相差几分。</p>'
   text+=f'<p><a href="{esc(q["evidence_artifact"])}">保存的报价证据</a></p>'
   if q.get('product_heading'):text+='<blockquote>'+esc(q['product_heading'])+'</blockquote>'
   if q.get('matching')=='database_same_brand_model_ignore_kv':text+='<p>采用同品牌型号的其他 KV 报价，非该 KV 的独立报价。</p>'
  else:text+='<p>'+esc(q['reason'])+'</p>'
  text+='</div>'
 return text+'</div>'
