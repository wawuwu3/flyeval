"""Discover actual chart/manual hyperlinks in downloaded public product pages."""
import json,re,sys,hashlib
from pathlib import Path
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from collect_motor_knowledge import Collector,OUT,save,Database

def main():
 c=Collector();added=0
 for f in (OUT/'documents').glob('*.json'):
  d=json.loads(f.read_text(encoding='utf-8'))
  if d['kind']!='product' or d['raw_path'].endswith('.pdf'):continue
  # Other manufacturers' direct PDF links are collected during the first pass.
  # Cobra additionally publishes its model-specific test charts as HTML.
  if 'innov8tivedesigns.com' not in d['url']:continue
  b=BeautifulSoup(Path(d['raw_path']).read_bytes(),'html.parser');links=[]
  for a in b.select('a[href]'):
   label=a.get_text(' ',strip=True);u=urljoin(d['final_url'],a['href'])
   if re.search(r'\.pdf(?:[?#]|$)',u,re.I):continue
   if re.search(r'(?:propeller|performance|motor).*data (?:chart|sheet)|prop.*test.*data|(?:/specs/.*\.html?$)|测试报告|测试数据|产品说明书',label+' '+u,re.I):
    if re.search(r'login|account|youtube|facebook|mailto:',u,re.I):continue
    links.append({'url':u,'label':label});c.enqueue(u,'technical_attachment',d['url']);added+=1
  if links:d['technical_links']=links;save(f,d)
  c.db.commit()
 c.db.commit();print(json.dumps({'technical_link_occurrences':added,'states':dict(c.db.execute('select state,count(*)from urls group by state'))}))
 # Content digests detect unintended changes in original component tables.
 snapshot=OUT/'original-tables-digests.json'
 if not snapshot.exists():
  db=Database();digests={}
  for t in ['motor','esc','propeller','battery','remodel']:
   data=db.query('SELECT * FROM '+t+';');digests[t]={'rows':len(data),'sha256':hashlib.sha256('\n'.join(sorted(data)).encode()).hexdigest()}
  save(snapshot,digests)
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');main()
