"""Join prices, configurations, flight predictions and public use evidence by case/profile."""
import html,json,re
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/uav-motor-db-matched-20261023'
AG=OUT/'agent'
LABELS={'original':'原机','balanced':'AI 均衡','endurance':'AI 续航优先','value':'AI 性价比（最低电机价）'}
def esc(s):return html.escape(str(s))
def load(name):return json.loads((AG/name).read_text(encoding='utf8'))
def money(v):return '待核价'if v is None else f'¥{v:,.2f}'
def number(v,n=1):return '未公开 / 无法计算'if v is None else f'{v:,.{n}f}'
def motor(m):return f"{m['brand']} {m['model']}"+(f" KV{m['kv']}"if 'KV'not in m['model'].upper()else'')
def key(m):
 s=re.sub(r'KV\s*\d+','',m['model'],flags=re.I)
 s=re.sub(r'(?<![A-Za-z0-9])\d+\s*KV\b','',s,flags=re.I)
 return re.sub(r'[^a-z0-9]','',(m['brand']+' '+s).lower())
def span(items,k,n=1):
 vs=[x['metrics'][k]for x in items if x['metrics'].get('success')and x['metrics'].get(k)is not None]
 if not vs:return '无法计算'
 lo,hi=min(vs),max(vs)
 return number(lo,n)if lo==hi else number(lo,n)+' - '+number(hi,n)
@lru_cache()
def data():
 comp=load('comparison.json');fs={r['case_id']:r for r in load('forward-comparison.json')['rows']};ps={r['case_id']:r for r in load('price-comparison.json')['rows']}
 usage=load('usage-20261027/usage-evidence.json')if(AG/'usage-20261027/usage-evidence.json').exists()else{'motors':[]}
 rows=[]
 for r in comp['rows']:
  f=fs[r['case_id']];p=ps[r['case_id']];schemes=[]
  for s in r['selected']:
   profile=s['profile'];a=next(x for x in f['agent']if x['profile']==profile);q=next(x for x in p['agent']if x['profile']==profile)
   u=next((x for x in usage['motors']if x['motor_key']==key(s['candidate']['motor'])),None)
   schemes.append(dict(profile=profile,candidate=s['candidate'],price=q,forward=a['metrics'],usage=u))
  rows.append(dict(case_id=r['case_id'],aircraft=r['aircraft'],condition=r['condition'],reference=r['reference'],original_price=p['original'],original_spec=f['source_spec'],original_mode=f['original_mode'],original_forward=f['original'],schemes=schemes))
 result=dict(updated='2026-10-27',pricing_date='2026-10-23',rows=rows)
 (AG/'unified-comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 return result
def overview():
 text='<section id="combined-overview"><h2>价格、完整配置与飞行参数一起看</h2><p>2026-10-27 更新整理；沿用 2026-10-23 的选型、报价和模型预测。每格同时显示电机组价格与性能，点击编号查看完整对照表及 AI 推荐电机的公开使用记录。</p><p>价格仅含电机组。未知价格保留缺失；预测使用各自电池与桨。原桨不在库的案例只列替代桨范围。<a href="../pdf/无人机选型_价格完整参数与网上使用情况_20261027.pdf">下载合并版 PDF</a> · <a href="agent/unified-comparison.json">合并数据</a></p><div class="scroll"><table id="combined-table"><thead><tr><th>任务</th><th>原机</th><th>AI 均衡</th><th>AI 续航优先</th><th>AI 性价比（最低电机价）</th></tr></thead><tbody>'
 for r in data()['rows']:
  t=r['condition'];text+=f'<tr><td><a href="#{r["case_id"]}">{r["case_id"]} {esc(r["aircraft"])}</a><small>{t["axes"]}旋翼 / {t["weight_kg"]}kg / {t["time_min"]}min</small></td>'
  text+=f'<td>{esc(motor(r["reference"]))}<b style="display:block">{money(r["original_price"]["set_price_cny"])}</b><small>预测悬停 {span(r["original_forward"],"hover_time_min")} min<br>电流 {span(r["original_forward"],"current_a",2)} A<br>{"替代桨估算"if r["original_mode"]=="substitute_prop_range"else"按原声明参数"if r["original_mode"]=="source_parameters"else"原配置无法预测"}</small></td>'
  for s in r['schemes']:
   c=s['candidate'];m=s['forward'];text+=f'<td>{esc(motor(c["motor"]))}<b style="display:block">{money(s["price"]["set_price_cny"])}</b><small>{c["battery"]["cells"]}S / {c["battery"]["capacity_mah"]}mAh<br>{esc(c["propeller"]["model"])}<br>悬停 {m["hover_time_min"]}min / {m["current_a"]}A<br>功率 {m["hover_electrical_power_w"]}W / 推重比 {m["thrust_ratio"]}<br>公开使用：{esc(s["usage"]["finding"]if s["usage"]else"检索中")}</small></td>'
  text+='</tr>'
 return text+'</tbody></table></div></section>'
def detail(cid,return_rows=False):
 r=next(x for x in data()['rows']if x['case_id']==cid);sp=r['original_spec'];ss=r['schemes'];p=r['original_price']
 metric=lambda k,n=1:[span(r['original_forward'],k,n)]+[number(s['forward'].get(k),n)for s in ss]
 candidates=lambda k:[s['candidate'][k]for s in ss]
 rows=[['电机 / KV / 数量',motor(r['reference'])+f" / {p['motor_count']}只"]+[motor(s['candidate']['motor'])+f" / {p['motor_count']}只"for s in ss],
       ['电机组参考价',money(p['set_price_cny'])]+[money(s['price']['set_price_cny'])for s in ss],
       ['单电机参考价',money(p.get('unit_price_cny'))]+[money(s['price'].get('unit_price_cny'))for s in ss],
       ['选型时电机组库内价','不适用']+[money(s['price'].get('selection_time_set_price_cny'))for s in ss],
       ['较原机价差','基准价']+['无法比较'if s['price']['delta_vs_original_cny']is None else f"{s['price']['delta_vs_original_cny']:+,.2f}元 / {s['price']['delta_vs_original_pct']:+.2f}%"for s in ss],
       ['电池串数 / 容量',f"{sp['cells']}S / "+(str(sp['capacity'])+'mAh'if sp['capacity']else'2×40Ah，接法不明')]+[f"{s['candidate']['battery']['cells']}S / {s['candidate']['battery']['capacity_mah']}mAh"for s in ss],
       ['电池类型','Li-ion'if r['condition']['battery_type']==2 else'LiPo']+[s['candidate']['battery']['type']for s in ss],
       ['螺旋桨',sp['prop']]+[s['candidate']['propeller']['model']for s in ss],
       ['电调','原记录未统一核对']+[s['candidate']['esc']['model']for s in ss],
       ['机架 / mm',str(sp['frame'])if sp['frame']else'未公开']+[str(s['candidate']['aircraft']['frame_mm'])for s in ss],
       ['整机重量 / kg',number(r['condition']['weight_kg'],2)]+[number(s['candidate']['aircraft']['total_weight_kg'],2)for s in ss],
       ['选型器悬停 / min','不适用']+[number(s['candidate']['aircraft']['hover_time_min'])for s in ss]]
 for label,k,n in [('正向预测悬停 / min','hover_time_min',1),('普通飞行预测 / min','normal_time_min',1),('悬停总电流 / A','current_a',2),('悬停电功率 / W','hover_electrical_power_w',1),('悬停电池端电压 / V','hover_operating_voltage_v',1),('推重比','thrust_ratio',2),('悬停油门 / %','hover_throttle_pct',1),('最大前飞速度 / m/s','max_speed_ms',1),('估算航程 / km','estimated_range_km',2),('电池估算质量 / kg','battery_mass_kg',2),('正向剩余载重 / kg','remaining_load_kg',2)]:rows.append([label]+metric(k,n))
 for label,obj,k,n in [('单电机最大电流 / A','motor','max_current_a',2),('单电机最大拉力 / kg','motor','single_max_thrust_kg',2),('最大拉力效率 / g/W','motor','max_thrust_efficiency_g_w',2),('单套电机桨电调质量 / kg','motor','powertrain_unit_mass_kg',3),('选型器单电机悬停电流 / A','performance','hover_current_per_motor_a',2),('选型器悬停效率 / g/W','performance','hover_efficiency_g_w',2),('桨直径 / inch','propeller','diameter_inch',1),('电池标称电压 / V','battery','nominal_voltage_v',1),('电池能量 / Wh','battery','energy_wh',1),('电池选择倍率 / C','battery','selected_c',1),('电池所需倍率 / C','battery','required_c',1),('选型器载荷余量 / kg','aircraft','payload_margin_kg',2)]:rows.append([label,'未公开 / 未统一计算']+[number(s['candidate'][obj].get(k),n)for s in ss])
 if return_rows:return rows
 text='<h3>原机与三个 AI 方案：价格 + 完整配置 + 飞行参数</h3><div class="scroll"><table class="unified-detail"><thead><tr><th>指标</th><th>原机</th><th>AI 均衡</th><th>AI 续航优先</th><th>AI 性价比（最低电机价）</th></tr></thead><tbody>'
 for row in rows:
  text+='<tr>'+''.join('<th>'+esc(v)+'</th>'if i==0 else'<td>'+esc(v)+'</td>'for i,v in enumerate(row))+'</tr>'
 text+='</tbody></table></div><h4>各方案报价来源</h4><div class="solutions">'
 for profile,q in [('original',p)]+[(s['profile'],s['price'])for s in ss]:
  text+='<div class="solution"><b>'+esc(LABELS[profile])+'</b><p>'+money(q['set_price_cny'])+'</p>'
  if q['known']:text+='<p><a href="'+esc(q['source_url'])+'" target="_blank" rel="noopener">'+esc(q['source_name'])+'</a><br>'+esc(q['checked_at'])+'</p><p>'+esc(q.get('note',''))+'</p>'
  else:text+='<p>'+esc(q.get('reason','无已核验报价'))+'</p>'
  text+='</div>'
 text+='</div><p class="notice">'+esc(sp['note'])+' 各指标范围分别取替代桨组合的最小和最大值，并非同一组设计。45 个正向结果均使用公式估算，详细实测点匹配数为 0。</p>'
 for s in ss:
  if s['forward'].get('safety_warnings'):text+='<p class="no">'+esc(LABELS[s['profile']]+'：'+'；'.join(s['forward']['safety_warnings']))+'</p>'
 text+='<h3>AI 选出的电机：网上实际使用情况</h3><p>检索日期 2026-10-27。相同品牌型号可作使用线索；KV、电压、桨、电池、构型或重量不同，都不能证明当前整套推荐配置已经实飞。</p><div class="solutions">'
 for s in ss:text+='<div class="solution"><b>'+esc(LABELS[s['profile']])+'</b>'+usage_block(s)+'</div>'
 return text+'</div>'
def usage_block(s):
 u=s.get('usage');c=s['candidate'];text='<h4>'+esc(motor(c['motor']))+'</h4>'
 if not u:return text+'<p>检索中</p>'
 text+='<p><b>'+esc(u['finding'])+'</b></p>'
 for e in u['evidence']:
  text+='<p>'+esc(e['summary'])+'</p><p><b>公开配置：</b>'+esc(e['configuration'])+'</p><p><b>与本方案差异：</b>'+esc(e['difference'])+'</p><blockquote>'+esc(e['quote'])+'</blockquote><a target="_blank" rel="noopener" href="'+esc(e['url'])+'">'+esc(e['title'])+'</a><small>原帖日期 '+esc(e['date'])+'；本轮核对 2026-10-27</small>'
 if not u['evidence']:text+='<p>'+esc(u['search_note'])+'</p>'
 return text
