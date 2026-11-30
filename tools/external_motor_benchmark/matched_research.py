"""Database-first public aircraft evidence collection. No database writes."""
import concurrent.futures,hashlib,json,re,time,urllib.parse,sys
from pathlib import Path
import requests
from lxml import html
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/uav-motor-db-matched-20261023'
RAW=OUT/'sources'
RAW.mkdir(parents=True,exist_ok=True)
def fetch(url):
 name=hashlib.sha256(url.encode()).hexdigest()[:20];p=RAW/(name+'.txt');m=RAW/(name+'.json')
 if p.exists() and m.exists():return json.loads(m.read_text(encoding='utf-8'))
 try:
  r=requests.get(url,headers={'User-Agent':'Mozilla/5.0'},timeout=(12,35));r.raise_for_status()
  body=r.content;p.write_bytes(body)
  meta=dict(url=url,final_url=r.url,status=r.status_code,path=str(p),sha256=hashlib.sha256(body).hexdigest(),fetched_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 except Exception as e:meta=dict(url=url,error=str(e))
 m.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8');return meta
def doc(meta):
 if meta.get('error'):return None
 return html.fromstring(Path(meta['path']).read_bytes())
def clean(el):
 for x in el.xpath('//script|//style|//nav|//header|//footer'):x.drop_tree()
 return re.sub(r'\s+',' ',el.text_content()).strip()
def batch(urls):
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:return list(pool.map(fetch,urls))
if __name__=='__main__':
 q='"MN4014" "330" drone'
 urls=['https://www.google.com/search?q='+urllib.parse.quote(q),'https://www.bing.com/search?format=rss&q='+urllib.parse.quote(q),'https://html.duckduckgo.com/html/?q='+urllib.parse.quote(q)]
 for m in batch(urls):
  d=doc(m);print(m['url'],m.get('error',''),clean(d)[:9000]if d is not None else '',flush=True)
