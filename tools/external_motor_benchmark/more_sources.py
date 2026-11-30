import concurrent.futures,json,re
from collect_sources import fetch,RAW,OUT
from lxml import html

URLS={
 'emax_products':'https://emaxmodel.com/products.json?limit=250',
 'emaxusa_products':'https://emax-usa.com/products.json?limit=250',
 'diatone_products_p2':'https://www.diatone.us/products.json?limit=250&page=2',
 'diatone_products_p3':'https://www.diatone.us/products.json?limit=250&page=3',
 'happy_category':'https://www.happymodel.cn/index.php/category/product/quadcopters/',
 'px4_kits':'https://docs.px4.io/main/en/frames_multicopter/kits.html',
 'px4_diy':'https://docs.px4.io/main/en/frames_multicopter/diy_builds.html',
}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  fs={pool.submit(fetch,u,n):n for n,u in URLS.items()}
  for f in concurrent.futures.as_completed(fs):
   m=f.result();print(json.dumps({'name':fs[f],**{k:v for k,v in m.items()if k in ('status','bytes','error')}}),flush=True)
 links=[]
 for name in ['px4_kits','px4_diy']:
  p=RAW/(name+'.txt')
  if not p.exists():continue
  s=html.fromstring(p.read_bytes());ms=s.xpath('//main')
  if not ms:continue
  from urllib.parse import urljoin
  for a in ms[0].xpath('.//a[@href]'):
   u=urljoin(URLS[name],a.get('href'));t=' '.join(a.text_content().split())
   if re.search('qav|x500|x650|s500|dji|f450|f550|tarot|omnicopter|octo|hex|iris|intel',t,re.I):links.append((t,u))
 print('PX4 links',links,flush=True)
 (OUT/'px4_links.json').write_text(json.dumps(links,ensure_ascii=False,indent=2),encoding='utf-8')
