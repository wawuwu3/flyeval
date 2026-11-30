"""Price the frozen original/Agent motor groups; never change or re-rank designs."""
import json,hashlib,sqlite3,re,shutil,sys,time
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
from bs4 import BeautifulSoup
from evaluate import matches,db_identity
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/uav-motor-db-matched-20261023';AG=OUT/'agent';SOURCES=AG/'price-sources'
sys.path.insert(0,str(ROOT/'rflysim.com/tools'))
from motor_price_crawler import extract_products
def load(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def dec(v):return Decimal(str(v))
def money(v):return dec(v).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
def main():
 SOURCES.mkdir(exist_ok=True)
 fxpath=AG/'price-exchange-rate.json'
 if not fxpath.exists():shutil.copyfile(ROOT/'output/motor-price-crawler-20261023/exchange-rate.json',fxpath)
 fx=load(fxpath);rates={'CNY':Decimal(1),**{c:Decimal(1)/dec(v)for c,v in fx['rates'].items()}}
 snapshot=load(AG/'motor-prices-snapshot.json');comparison=load(AG/'comparison.json')
 manual=load(AG/'price-product-candidates.json')+load(AG/'price-extra-candidates.json')
 # Explicitly reviewed product/model mappings; no fuzzy product matching.
 specs=[
  ('T-MOTOR','MN7005',230,'/cn/product/mn7005-kv230-motor-antigravity-type.html',1,'MN7005', '原文明确 Antigravity MN7005；采用同 KV 商品报价。'),
  ('T-MOTOR','MN801S',120,'/cn/product/mn801-s-kv120-motor-navigator-type.html',1,'MN801-S','MN801-S 与 MN801S 仅连接符不同；保留 S。'),
  ('T-MOTOR','MN5006',450,'/cn/product/mn5006-kv450-motor-antigravity-type.html',1,'MN5006','官网商品带 Antigravity 系列名，按声明 MN5006/KV450 报价；推荐库标签未注明系列，代际须在采购前核对。'),
  ('T-MOTOR','MN4004',300,'/cn/product/mn4004-kv300-motor-antigravity-type.html',2,'MN4004','官网为 Antigravity MN4004，899元为2只装；推荐的基础 MN4004 标签未注明系列，代际须核对。'),
  ('T-MOTOR','Antigravity 4004',300,'/cn/product/mn4004-kv300-motor-antigravity-type.html',2,'MN4004','显式商品别名：Antigravity 4004 → 官网 Antigravity MN4004；按2只装拆分。'),
  ('T-MOTOR','U8 lite L',110,'/cn/product/u8lite-l-kv110-u-efficiency.html',1,'U8 Lite L','保留 Lite 和 L 后缀，与基础 U8、U8 II 不合并。'),
  ('SunnySky','V4004',300,'https://sunnyskyusa.com/collections/v-motors/products/sunnysky-v4004-motors',1,'V4004','SunnySky USA 的 V4004 商品；KV300/400 均为49.99美元。')]
 supplements=[]
 for brand,model,kv,slug,pack,token,note in specs:
  h=next(x for x in manual if x['evidence_url'].endswith(slug)and x['product'].get('currency')in rates)
  db=sqlite3.connect((ROOT/h['database']).resolve().as_uri()+'?mode=ro',uri=True)
  found=db.execute('SELECT evidence,fetched_at,sha256 FROM pages WHERE url=?',(h['evidence_url'],)).fetchone();db.close()
  assert found and found[0],'Missing preserved price evidence'
  p=Path(found[0]);body=p.read_bytes();sha=hashlib.sha256(body).hexdigest();assert sha==found[2]
  soup=BeautifulSoup(body,'html.parser');title=' '.join(x.get_text(' ',strip=True)for x in soup.find_all('h1'))
  assert token.lower()in title.lower(),(title,token)
  if pack==2:assert '2个/套'in title,'Two-pack count must be explicit in primary product heading'
  name=sha[:20]+'.html';target=SOURCES/name
  if not target.exists():target.write_bytes(body)
  prod=h['product']
  offers,_=extract_products(body.decode('utf8',errors='replace'),h['evidence_url'])
  assert any(dec(p['amount'])==dec(prod['amount'])and p['currency']==prod['currency']and token.lower()in p['title'].lower()for p in offers),'Stored product quote not present in preserved product-scoped evidence'
  q=dict(brand=brand,model=model,kv=kv,amount=prod['amount'],currency=prod['currency'],pack_count=pack,source_name=h['source'],source_url=prod['url'],checked_at=found[1],status='reviewed_public_product',matching='explicit_product_model_kv',note=note,product_heading=title,evidence_artifact='agent/price-sources/'+name,evidence_sha256=sha,availability=prod.get('available'))
  supplements.append(q)
 save(AG/'price-reviewed-quotes.json',supplements)
 def resolve(motor):
  valid={'verified_catalog','verified_manual','model_kv_ignored'}
  reviewed=[r for r in snapshot.get('manual_observations',[])if matches(motor,dict(brand=r['brand'],model=r['model']))and dec(r['price_cny'])>0]
  # Prefer recorded, reviewed quotes for the exact KV when available.
  candidates=[r for r in snapshot['motor']if r['price_match_status']in valid and r.get('price_cny')and dec(r['price_cny'])>0 and matches(motor,dict(brand=r['brand'],model=r['type']),False)]
  exact=[r for r in candidates if matches(motor,dict(brand=r['brand'],model=r['type']))]
  chosen=sorted(exact or candidates,key=lambda r:(r.get('price_checked_at')or'',int(r['num'])),reverse=True)
  if reviewed:
   r=max(reviewed,key=lambda x:int(x['id']))
   q=dict(brand=r['brand'],model=r['model'],kv=db_identity(dict(brand=r['brand'],model=r['model']))[2],amount=r['amount'],currency=r['currency'],pack_count=1,source_name=r['source_name'],source_url=r['source_url'],checked_at=r['checked_at'],status='verified_manual',matching='manual_review_exact_model_kv',note='库内已审核的单电机参考报价；与选型器手动审核价格优先级一致。',database_observation_id=r['id'],database_price_cny=r['price_cny'],evidence_artifact='agent/motor-prices-snapshot.json')
  elif chosen:
   r=chosen[0]
   q=dict(brand=r['brand'],model=r['type'],kv=db_identity(dict(brand=r['brand'],model=r['type']))[2],amount=r.get('price_amount')or r['price_cny'],currency=r.get('price_currency')or'CNY',pack_count=1,source_name=r['price_source_name'],source_url=r['price_source_url'],checked_at=r['price_checked_at'],status=r['price_match_status'],matching='database_exact_kv'if exact else'database_same_brand_model_ignore_kv',note='库内已记录的单电机参考报价；非原机购买实付。',database_motor_num=r['num'],database_price_cny=r['price_cny'],evidence_artifact='agent/motor-prices-snapshot.json')
  else:
   q=next((dict(q)for q in supplements if matches(motor,q)),None)
  if not q:return dict(known=False,reason='未找到可核对的同品牌完整型号报价；不按相似型号、套装或配件价格补空。')
  assert q['currency']in rates,'Missing reference FX'
  rate=rates[q['currency']]
  q.update(known=True,unit_price_cny=float(money(dec(q['amount'])*rate/q['pack_count'])),pack_price_cny=float(money(dec(q['amount'])*rate)),fx_cny_per_original_unit=str(rate),fx_date=fx['date']if q['currency']!='CNY'else None)
  return q
 def group(motor,n):
  q=resolve(motor);q.update(motor=motor,motor_count=n,set_price_cny=None)
  if q['known']:
   assert n%q['pack_count']==0
   q['set_price_cny']=float(money(dec(q['pack_price_cny'])*(n//q['pack_count'])))
  return q
 rows=[]
 for r in comparison['rows']:
  n=r['condition']['axes']*r['condition']['props_per_axis'];original=group(r['reference'],n);schemes=[]
  for s in r['selected']:
   q=group(s['candidate']['motor'],n);baseline=original['set_price_cny'];price=q['set_price_cny']
   q.update(profile=s['profile'],selection_time_unit_price_cny=s['candidate']['motor']['unit_price_cny'],selection_time_set_price_cny=s['candidate']['motor']['set_price_cny'],delta_vs_original_cny=None,delta_vs_original_pct=None)
   if price is not None and baseline is not None:
    q['delta_vs_original_cny']=float(money(dec(price)-dec(baseline)));q['delta_vs_original_pct']=float(money((dec(price)/dec(baseline)-1)*100))
   schemes.append(q)
  rows.append(dict(case_id=r['case_id'],aircraft=r['aircraft'],original=original,agent=schemes))
 summary=dict(price_scope='仅电机组参考采购价，不是整机总价；不含电调、桨、电池、机架、税费和运费',matching_criterion='品牌＋完整型号，优先同KV；基础系列与官网系列名的差异逐项说明',valuation_date_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),cases=len(rows),original_known=sum(r['original']['known']for r in rows),agent_known=sum(q['known']for r in rows for q in r['agent']),agent_total=sum(len(r['agent'])for r in rows),comparable_pairs=sum(q['delta_vs_original_cny']is not None for r in rows for q in r['agent']),fx_reference_date=fx['date'],original_purchase_prices_available=False,missing_not_zero=True,designs_reranked=False)
 save(AG/'price-comparison.json',dict(summary=summary,rows=rows))
 files=[AG/'price-reviewed-quotes.json',AG/'motor-prices-snapshot.json',fxpath,*{OUT/q['evidence_artifact']for q in supplements}]
 save(AG/'price-verification.json',dict(summary=summary,source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files},pack_count_reviewed=True,source_files_preserved=True))
 print(json.dumps(summary,ensure_ascii=False,indent=2))
 for r in rows:print(r['case_id'],r['original']['set_price_cny'],[(q['profile'],q['set_price_cny'],q['delta_vs_original_cny'])for q in r['agent']])
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');main()
