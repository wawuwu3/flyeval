"""Read-only, bounded price evidence lookup, independent of running price crawlers."""
from pathlib import Path
import json,hashlib,time,concurrent.futures,urllib.parse,re,sys
import requests
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding='utf8')
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/uav-motor-db-matched-20261023/agent/price-sources'
OUT.mkdir(parents=True,exist_ok=True)
def fetch(url):
 key=hashlib.sha256(url.encode()).hexdigest()[:20];meta=OUT/(key+'.json');body=OUT/(key+'.txt')
 if meta.exists():return json.loads(meta.read_text(encoding='utf8'))
 try:
  r=requests.get(url,timeout=(10,25),headers={'User-Agent':'Mozilla/5.0'});r.raise_for_status();body.write_bytes(r.content)
  d=dict(url=url,final_url=r.url,status=r.status_code,path=str(body),sha256=hashlib.sha256(r.content).hexdigest(),checked_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 except Exception as e:d=dict(url=url,error=str(e))
 meta.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf8');return d
def text(d):
 if d.get('error'):return d['error']
 body=Path(d['path']).read_bytes();b=BeautifulSoup(body,'xml'if body.lstrip().startswith(b'<?xml')else'html.parser')
 for x in b(['script','style','nav','footer']):x.decompose()
 return re.sub(r'\s+',' ',b.get_text(' ',strip=True))
def main():
 qs=['"T-Motor MN801S" price','"SunnySky X4108S" price','"Hobbywing M4006 HighProt" price','"Hobbywing M8110 Light" price','"DJI E310 2312" motor price','"DJI E2000 6010" motor price','"T-Motor MN4004" price','"JFRC U2216" price']
 base='https://www.bing.com/search?format=rss&q='if '--bing'in sys.argv else'https://www.google.com/search?q='
 urls=[base+urllib.parse.quote(q)for q in qs]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:rs=list(pool.map(fetch,urls))
 for q,r in zip(qs,rs):print(q,'\n',text(r)[:5500],'\n',flush=True)
if __name__=='__main__':main()
