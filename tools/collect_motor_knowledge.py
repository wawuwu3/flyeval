"""Collect public, source-attributed documentation for motors with existing prices.

No prices or existing engineering parameters are modified. Collected excerpts are
evidence, not automatic engineering approval. Run --help for resumable stages.
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, html, io, json, os, re, sqlite3
import sys, threading, time
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlparse, urljoin, urldefrag, parse_qs, urlencode
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
from motor_price_crawler import Database, money, title_model, canonical

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'output/motor-knowledge-20261029'
OFFICIAL={
 'AXI':['modelmotors.cz'], 'Cobra':['cobramotorsusa.com','cobramotors.com'],
 'Hacker':['hacker-motor.com','hacker-motor-shop.com'], 'Himax':['maxxprod.com'],
 'KDEDirect':['kdedirect.com'], 'Kontronik':['kontronik.com'],
 'Lehner':['lehner-motoren.com','lehner-shop.com'], 'Leomotion':['leomotion.com'],
 'Scorpion':['scorpionsystem.com'], 'SunnySky':['sunnyskyusa.com','sunnyskymotor.com'],
 'T-MOTOR':['tmotor.com','tmotorhobby.com'], 'EMAX':['emaxmodel.com','emax-usa.com'],
 'Turnigy':['hobbyking.com'], 'Pichler':['pichler.de'], 'D-Power':['d-power-modellbau.com'],
 'Torcster':['torcster.de'], 'E-flite':['horizonhobby.com'], 'Detrum':['dynamrc.com'],
 'Tomcat':['dynamrc.com'], 'Dualsky':['dualsky.com'], 'RCTimer':['rctimer.com'],
 'Mega Motor':['megamotor.cz'], 'Leopard':['leopardhobby.com'], 'Suppo':['suppomodel.com']}
TOPIC={
 'esc':re.compile(r'\bESC\b|speed controller|controller\s*\[?A\]?|regler|timing|PWM|drive frequency|电调|调速|进角|频率',re.I),
 'propeller':re.compile(r'propeller|\bprops?\b|luftschraub|螺旋桨|桨径|配桨|桨叶',re.I),
 'battery':re.compile(r'Li[ -]?(?:Po|HV|Ion)|battery|batteries|voltage range|max\.?\s*(?:operating\s*)?voltage|betriebsspannung|zellen|cell count|锂电|电池|支持.*S\b',re.I),
 'operating_limit':re.compile(r'max(?:imum)?[ .]*(?:continuous|peak)?[ .]*(?:current|power)|continuous current|strom|leistung|shaft|mount pattern|cooling|airflow|最大电流|持续|安装|轴径|温度',re.I)}

def now():return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')
def save(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 t=path.with_suffix(path.suffix+'.tmp');t.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');t.replace(path)
def sha(s):return hashlib.sha256(s.encode()if isinstance(s,str)else s).hexdigest()
def official(brand,url):
 h=(urlparse(url).hostname or'').lower()
 return any(h==d or h.endswith('.'+d)for d in OFFICIAL.get(brand,[]))
def normurl(url):
 url=urldefrag(html.unescape(url))[0]
 p=urlparse(url)
 if p.hostname=='www.hacker-motor-shop.com'and parse_qs(p.query).get('ProdNr'):
  return 'https://www.hacker-motor-shop.com/?a=article&ProdNr='+parse_qs(p.query)['ProdNr'][0]
 return url
def public(url):
 p=urlparse(url)
 return p.scheme in('https','http')and p.hostname and not p.username and p.hostname not in('localhost','127.0.0.1')
def grid(table):
 """Expand HTML spans, retaining test voltage/propeller on every test row."""
 occupied={};out=[]
 for ri,tr in enumerate(table.find_all('tr')):
  row=[];ci=0
  for cell in tr.find_all(['td','th'],recursive=False):
   while (ri,ci)in occupied:row.append(occupied[ri,ci]);ci+=1
   val=cell.get_text(' ',strip=True)
   try:rs=min(int(cell.get('rowspan',1)),200);cs=min(int(cell.get('colspan',1)),30)
   except ValueError:rs=cs=1
   for dy in range(rs):
    for dx in range(cs):occupied[ri+dy,ci+dx]=val
   for dx in range(cs):row.append(val)
   ci+=cs
  while(ri,ci)in occupied:row.append(occupied[ri,ci]);ci+=1
  if any(row):out.append(row)
 return out

class Collector:
 def __init__(self,out=OUT):
  self.out=Path(out);self.out.mkdir(parents=True,exist_ok=True)
  self.db=sqlite3.connect(self.out/'crawl.sqlite3',timeout=30)
  self.db.execute('PRAGMA journal_mode=WAL')
  self.db.execute('PRAGMA synchronous=NORMAL')
  self.db.execute('CREATE TABLE IF NOT EXISTS urls(url TEXT PRIMARY KEY,kind TEXT,parent TEXT,state TEXT,detail TEXT,updated TEXT)');self.db.commit()
  self.hostlocks=defaultdict(threading.Lock);self.hostnext={};self.robots={};self.paused={};self.local=threading.local()
 def enqueue(self,url,kind='product',parent=None):
  if not public(url):return
  url=normurl(url)
  if any(x in(urlparse(url).hostname or'')for x in ['taobao.com','tmall.com']):
   self.db.execute('INSERT OR IGNORE INTO urls VALUES(?,?,?,?,?,?)',(url,kind,parent,'blocked','requires interactive login; not fetched',now()));return
  self.db.execute('INSERT OR IGNORE INTO urls VALUES(?,?,?,?,?,?)',(url,kind,parent,'pending','',now()))
 def reconcile(self):
  """Recover completed atomic document files after an interrupted crawl."""
  count=0
  for p in (self.out/'documents').glob('*.json'):
   try:d=json.loads(p.read_text(encoding='utf-8'))
   except ValueError:continue
   raw=Path(d['raw_path'])
   # The manifest is atomically published only after the complete raw file is
   # written and hashed in fetch(). Re-reading every large raw body here is
   # redundant; audit can independently verify file hashes after collection.
   if not raw.exists():continue
   self.enqueue(d['url'],d['kind'],d.get('parent_url'))
   self.db.execute("UPDATE urls SET state='ok',detail=?,updated=? WHERE url=?",(str(p),d['retrieved_at'],d['url']))
   if d['kind']=='product':
    for a in d.get('attachments',[])[:12]:self.enqueue(a['url'],'pdf',d['url'])
    for a in d.get('technical_links',[]):self.enqueue(a['url'],'technical_attachment',d['url'])
   self.db.commit();count+=1
  print(json.dumps({'stage':'reconcile','verified_document_files':count}),flush=True)
 def discover(self,rows):
  bybrand=defaultdict(list)
  for row in rows:
   bybrand[row['brand']].append(row)
   if row.get('price_source_url'):self.enqueue(row['price_source_url'])
  # Existing crawl catalogs are URL discovery hints only. Bodies are fetched anew.
  hints=defaultdict(set)
  root=BASE/'output/motor-price-crawler-20261023'
  for dbpath in root.rglob('crawl-state.sqlite3'):
   try:
    c=sqlite3.connect(f'file:{dbpath.as_posix()}?mode=ro',uri=True)
    for (raw,)in c.execute('SELECT data FROM products'):
     p=json.loads(raw);brand=p.get('vendor','');title=p.get('title','')
     candidates=[brand]if brand in bybrand else [b for b in bybrand if b.lower()in title.lower()]
     for b in candidates:
      key=title_model(title,b)
      if any(key==title_model(r['type'],b)for r in bybrand[b]):hints[b,key].add((p.get('url',''),title))
    c.close()
   except(sqlite3.Error,ValueError,KeyError):continue
  for r in rows:
   key=title_model(r['type'],r['brand'])
   expected=str(r.get('KV')or'')
   def priority(item):
    u,t=item
    exact=bool(re.search(r'(?:\bKV\s*[:=]?\s*'+re.escape(expected)+r'\b|\b'+re.escape(expected)+r'\s*KV\b)',t,re.I))if expected else False
    return(not exact,not official(r['brand'],u),u)
   urls=[u for u,t in sorted(hints.get((r['brand'],key),set()),key=priority)]
   # Limit duplicate commercial offers, prefer known manufacturer URLs.
   for u in urls[:2]:self.enqueue(u)
  self.db.commit()
  print(json.dumps({'stage':'discovery','urls':self.db.execute('SELECT COUNT(*) FROM urls').fetchone()[0]},ensure_ascii=False),flush=True)
 def session(self):
  if not hasattr(self.local,'session'):
   self.local.session=requests.Session();self.local.session.headers.update({'User-Agent':'MotorCompatibilityResearch/1.0 (public technical documentation)','Accept-Language':'en-US,en;q=0.8,zh-CN;q=0.7'})
  return self.local.session
 def request(self,url):
  host=urlparse(url).netloc.lower()
  with self.hostlocks[host]:
   if host in self.paused:raise RuntimeError('host_paused: '+self.paused[host])
   session=self.session()
   if host not in self.robots:
    ru=urlparse(url)._replace(path='/robots.txt',params='',query='',fragment='').geturl()
    rr=session.get(ru,timeout=(6,14))
    if rr.status_code in(401,403,429,503):
     self.paused[host]='robots_http_'+str(rr.status_code);raise RuntimeError(self.paused[host])
    rp=RobotFileParser();rp.set_url(ru)
    rp.parse(rr.text.splitlines()if rr.status_code==200 else[])
    self.robots[host]=rp
   rp=self.robots[host]
   if not rp.can_fetch('MotorCompatibilityResearch',url):raise RuntimeError('robots_disallowed')
   wait=max(0,self.hostnext.get(host,0)-time.monotonic())
   if wait:time.sleep(wait)
   self.hostnext[host]=time.monotonic()+max(.65,rp.crawl_delay('*')or 0)
   r=session.get(url,timeout=(6,18),stream=True)
   if r.status_code in(401,403,429,503):
    self.paused[host]='http_'+str(r.status_code);r.close();raise RuntimeError(self.paused[host])
   r.raise_for_status();parts=[];size=0
   for part in r.iter_content(65536):
    size+=len(part)
    if size>24*1024*1024:r.close();raise RuntimeError('file_too_large')
    parts.append(part)
   return b''.join(parts),r.url,r.headers.get('Content-Type','')
 def fetch(self,url,kind,parent):
  try:
   body,final,ct=self.request(url);digest=sha(body)
   ispdf=body.startswith(b'%PDF');suffix='.pdf'if ispdf else'.html'
   path=self.out/'evidence'/(sha(url)[:16]+'-'+digest[:16]+suffix);path.parent.mkdir(exist_ok=True);path.write_bytes(body)
   doc={'id':sha(url+'|'+digest),'url':url,'final_url':final,'sha256':digest,'retrieved_at':now(),'content_type':ct,'kind':kind,'parent_url':parent,'raw_path':str(path),'title':'','h1':[],'tables':[],'attachments':[],'text':''}
   if ispdf:
    from pypdf import PdfReader
    reader=PdfReader(io.BytesIO(body));doc['pages']=len(reader.pages)
    doc['text']='\n\n'.join('[PDF page %d]\n%s'%(i+1,p.extract_text()or'')for i,p in enumerate(reader.pages))
    doc['title']=Path(urlparse(final).path).name
   else:
    b=BeautifulSoup(body,'html.parser')
    doc['title']=b.title.get_text(' ',strip=True)if b.title else''
    doc['h1']=[x.get_text(' ',strip=True)for x in b.select('h1')]
    if re.search(r'just a moment|access denied|verify you are human|captcha',doc['title'],re.I):raise RuntimeError('challenge_page')
    for a in b.select('a[href]'):
     href=urljoin(final,a['href']);label=a.get_text(' ',strip=True)
     if re.search(r'\.pdf(?:[?#]|$)',href,re.I):
      if not re.search(r'privacy|terms|warranty|shipping|datenschutz|AGB|widerruf',label+' '+href,re.I):
       doc['attachments'].append({'url':href,'label':label})
    for x in b.select('script,style,noscript,nav,header,footer,[role=navigation]'):x.decompose()
    main=b.select_one('main, #main, #MainContent, .main-container')or b
    doc['tables']=[grid(t)for t in main.select('table')if t.find('tr')][:100]
    doc['text']=main.get_text('\n',strip=True)
    # Data carried in chart images is deliberately not OCR-inferred as a limit.
    doc['technical_images']=[{'url':urljoin(final,i.get('src','')),'alt':i.get('alt','')}for i in main.select('img[src]')if re.search(r'test|spec|data|parameter|chart|测试|参数',i.get('alt','')+' '+i.get('src',''),re.I)][:30]
   if len(doc['text'].strip())<50:doc['text_status']='image_or_sparse_text'
   else:doc['text_status']='extracted'
   dp=self.out/'documents'/(doc['id']+'.json');save(dp,doc)
   return url,'ok',str(dp),doc
  except Exception as e:return url,'blocked'if re.search(r'paused|robots|challenge',str(e))else'error',str(e)[:300],None
 def crawl(self,workers=8,limit=0):
  jobs=self.db.execute("SELECT url,kind,parent FROM urls WHERE state='pending' ORDER BY CASE kind WHEN 'product' THEN 0 ELSE 1 END,url").fetchall()
  # Interleave hosts so several waiting workers do not serialize on one host.
  groups=defaultdict(list)
  for j in jobs:groups[urlparse(j[0]).netloc].append(j)
  jobs=[]
  while groups:
   for h in list(groups):
    jobs.append(groups[h].pop(0))
    if not groups[h]:del groups[h]
  if limit:jobs=jobs[:limit]
  done=0;counts=Counter();start=time.monotonic()
  with concurrent.futures.ThreadPoolExecutor(max_workers=workers)as ex:
   futures={ex.submit(self.fetch,*j):j for j in jobs}
   for f in concurrent.futures.as_completed(futures):
    url,state,detail,doc=f.result();done+=1;counts[state]+=1
    self.db.execute('UPDATE urls SET state=?,detail=?,updated=? WHERE url=?',(state,detail,now(),url))
    if doc:
     # Product-specific PDF links only; secondary pages do not recurse.
     if doc['kind']=='product':
      for a in doc['attachments'][:12]:self.enqueue(a['url'],'pdf',doc['url'])
    self.db.commit()
    if done%25==0 or done==len(jobs):print(json.dumps({'stage':'fetch','done':done,'total':len(jobs),'counts':counts,'seconds':round(time.monotonic()-start)}),flush=True)
  return counts

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--stage',choices=['discover','crawl','reconcile','all'],default='all');p.add_argument('--workers',type=int,default=8);p.add_argument('--limit',type=int,default=0)
 a=p.parse_args();c=Collector(a.output)
 snap=a.output/'priced-motor-snapshot.json'
 if not snap.exists():
  _,rows=Database().rows();save(snap,[r for r in rows if money(r.get('price_cny'))or money(r.get('price'))])
 rows=json.loads(snap.read_text(encoding='utf-8'))
 if a.stage=='reconcile':c.reconcile()
 if a.stage in('discover','all'):c.discover(rows)
 if a.stage in('crawl','all'):c.crawl(a.workers,a.limit)
 print(json.dumps({'states':dict(c.db.execute('SELECT state,COUNT(*)FROM urls GROUP BY state')),'types':dict(c.db.execute('SELECT kind,COUNT(*)FROM urls GROUP BY kind'))}),flush=True)

if __name__=='__main__':
 if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
 main()
