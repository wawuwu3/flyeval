"""Read public build and flight reports for the frozen Agent recommendations."""
import concurrent.futures, hashlib, json, re, sys, time, urllib.parse
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/uav-motor-db-matched-20261023/agent/usage-20261027'
RAW=OUT/'sources'
QUERIES=['M4006','MN5006','X2814','E310','MN3508','X2216','MN4004','V4004','Antigravity 4004','U2216','U8 PRO','E2000','TA6012','U8 lite','M8110','U12']

def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
def fetch(url):
 RAW.mkdir(parents=True,exist_ok=True)
 digest=hashlib.sha256(url.encode()).hexdigest()[:20];p=RAW/(digest+'.body');m=RAW/(digest+'.json')
 if m.exists():return json.loads(m.read_text(encoding='utf8'))
 try:
  r=requests.get(url,headers={'User-Agent':'Mozilla/5.0 (public UAV configuration research)'},timeout=(10,25));r.raise_for_status();p.write_bytes(r.content)
  d=dict(url=url,final_url=r.url,status=r.status_code,path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(r.content).hexdigest(),checked_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 except Exception as e:d=dict(url=url,error=str(e))
 save(m,d);return d
def read(d):
 if 'error'in d:return {}
 try:return json.loads((ROOT/d['path']).read_bytes())
 except:return {}
def plain(s):return re.sub(r'\s+',' ',BeautifulSoup(s,'html.parser').get_text(' ',strip=True)).strip()
def search():
 results=[]
 for q in QUERIES:
  m=fetch('https://discuss.ardupilot.org/search.json?q='+urllib.parse.quote(q));d=read(m)
  results.append(dict(query=q,source=m,posts=d.get('posts',[]),topics=d.get('topics',[])))
  print(q,'topics',len(d.get('topics',[])),m.get('error',''),flush=True)
  if '429'in m.get('error',''):break
  time.sleep(.7)
 save(OUT/'search-results.json',results)
def topics():
 searches=json.loads((OUT/'search-results.json').read_text(encoding='utf8'));chosen={}
 for s in searches:
  # Search hits are leads; fetch complete threads before accepting any claim.
  for p in s['posts'][:4]:
   t=next((t for t in s['topics']if t['id']==p['topic_id']),None)
   if t:chosen[t['id']]=t
 urls=['https://discuss.ardupilot.org/t/'+t['slug']+'/'+str(t['id'])+'.json'for t in chosen.values()]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:rs=list(pool.map(fetch,urls))
 records=[]
 for m in rs:
  d=read(m)
  if not d:continue
  posts=[dict(id=p['id'],number=p['post_number'],date=p['created_at'],author=p.get('username'),text=plain(p['cooked']))for p in d.get('post_stream',{}).get('posts',[])]
  records.append(dict(id=d['id'],title=d['title'],slug=d['slug'],source=m,posts=posts))
 save(OUT/'threads.json',records)
 for r in records:
  print('\nTOPIC',r['id'],r['title'])
  for p in r['posts']:
   if any(re.search(re.escape(q).replace(r'\ ','[ -]?'),p['text'],re.I)for q in QUERIES):print('POST',p['number'],p['date'],p['text'][:6500])
def focused():
 searches=json.loads((OUT/'search-results.json').read_text(encoding='utf8'))
 ids=[111231,133957,15791,63262,118484,36921]
 urls=[]
 for ident in ids:
  t=next((t for s in searches for t in s['topics']if t['id']==ident),None)
  urls.append('https://discuss.ardupilot.org/t/'+(t['slug']+'/'if t else'')+str(ident)+'.json')
 records=[]
 for url in urls:
  m=fetch(url);d=read(m)
  if d:
   posts=[dict(id=p['id'],number=p['post_number'],date=p['created_at'],author=p.get('username'),text=plain(p['cooked']))for p in d.get('post_stream',{}).get('posts',[])]
   records.append(dict(id=d['id'],title=d['title'],slug=d['slug'],source=m,posts=posts))
  if '429'in m.get('error',''):break
  time.sleep(.7)
 save(OUT/'focused-threads.json',records)
 for r in records:
  print('\nTOPIC',r['id'],r['title'])
  for p in r['posts'][:7]:print('POST',p['number'],p['date'],p['text'][:5500])
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8');OUT.mkdir(parents=True,exist_ok=True)
 search()if '--search'in sys.argv else focused()if '--focused'in sys.argv else topics()
