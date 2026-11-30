"""Show unmatched observations for adapter review, never relax identity automatically."""
from collections import defaultdict,Counter
import json
from pathlib import Path
import sqlite3
from motor_price_crawler import canonical,title_model,has_brand,Database,money,BAD,PACK,dump,strip_specifications

root=Path(__file__).resolve().parents[2]/'output/motor-price-crawler-20261023'
sources=json.loads(Path(__file__).with_name('motor_price_sources.json').read_text(encoding='utf-8'))['sources']
expansion=root/'expansion-sources.json'
if expansion.exists():sources+=json.loads(expansion.read_text(encoding='utf-8'))['sources']
byname={s['name']:s for s in sources};idx=defaultdict(dict)
for r in Database().rows()[1]:
    if not money(r['price_cny']):idx[r['brand']][canonical(r['type'])]=r['type']
out=[];seen=set();counts=Counter()
for file in [root/'crawl-state.sqlite3',root/'retail/crawl-state.sqlite3',root/'expansion70/crawl-state.sqlite3']:
    c=sqlite3.connect(file)
    for source,raw in c.execute('SELECT source,data FROM products'):
        s=byname.get(source)
        if not s:continue
        p=json.loads(raw);t=p['title']
        if BAD.search(strip_specifications(t))or PACK.search(t)or(source,t)in seen:continue
        seen.add((source,t))
        for b in s.get('brands',[s.get('brand')]):
            if not has_brand(t+' '+p.get('vendor',''),b)and not s.get('brand_authoritative'):continue
            m=title_model(t,b)
            if m in idx[b]:continue
            hits=sorted((k for k in idx[b] if len(k)>4 and k in m),key=len,reverse=True)
            if not hits:continue
            out.append(dict(brand=b,title=t,database_type=idx[b][hits[0]],clean_title=m,amount=p['amount'],currency=p['currency'],url=p['url'],source=source))
            counts[b]+=1
    c.close()
dump(root/'matching-review.json',out)
print(counts)
for b in counts:
    print(b,[(x['database_type'],x['title'],x['amount'])for x in out if x['brand']==b][:16])
