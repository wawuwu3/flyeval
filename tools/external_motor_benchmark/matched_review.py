from matched_research import *
from evaluate import db_identity
def topics_from_cache():
 rows=[]
 for p in RAW.glob('*.json'):
  m=json.loads(p.read_text(encoding='utf-8'))
  if '/t/'not in m.get('url','')or m.get('error'):continue
  d=json.loads(Path(m['path']).read_text(encoding='utf-8'))
  if not d.get('post_stream'):continue
  posts=[dict(number=x['post_number'],username=x['username'],body=clean(html.fromstring('<div>'+x.get('cooked','')+'</div>')))for x in d['post_stream']['posts']]
  rows.append(dict(id=d['id'],title=d['title'],url=m['url'][:-5],source=m,posts=posts))
 return rows
def main():
 catalog=json.loads((ROOT/'output/uav-motor-benchmark-20261023/database_catalog.json').read_text(encoding='utf-8'))
 models={}
 for mode,rs in catalog.items():
  for r in rs:
   ident=db_identity(r);label=re.sub(r'KV\s*\d+','',r['MotorModel'],flags=re.I);label=re.sub(r'(?<![a-zA-Z0-9])\d+\s*KV','',label,flags=re.I).strip(' -')
   if ident not in models:models[ident]=dict(brand=r['MotorBrand'],model=label,kv=ident[2],modes=[],db_label=r['MotorModel'])
   if mode not in models[ident]['modes']:models[ident]['modes'].append(mode)
 rows=[]
 for t in topics_from_cache():
  owner=t['posts'][0]['username'];ps=[p for p in t['posts']if p['username']==owner]
  for p in ps:
   body=p['body'];hits=[]
   for ident,m in models.items():
    pattern=r'(?<![a-zA-Z0-9])'+r'[\s.\-]*'.join(re.escape(x)for x in re.findall(r'[a-zA-Z]+|\d+|\+',m['model']))+r'(?![a-zA-Z0-9])'
    for match in re.finditer(pattern,body,re.I):
     start=max(0,match.start()-90);end=min(len(body),match.end()+100);context=body[start:end]
     if not re.search(r'(?:KV\s*[-:]?\s*'+str(m['kv'])+r'\b|\b'+str(m['kv'])+r'\s*KV)',context,re.I):continue
     # Family tokens such as U8 must not absorb Lite/II/Pro variants.
     tail=body[match.end():match.end()+20]
     if re.match(r'\s*(?:II|Pro|Lite|Plus|EVO|V2)\b',tail,re.I):continue
     if m not in [h['motor']for h in hits]:hits.append(dict(motor=m,quote=context))
   if hits:rows.append(dict(topic_id=t['id'],username=owner,title=t['title'],url=t['url']+'/'+str(p['number']),post_number=p['number'],body=body,hits=hits,source=t['source']))
 (OUT/'review_candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
 lines=[]
 for r in sorted(rows,key=lambda r:r['topic_id']):
  lines.append('\n### '+str(r['topic_id'])+' / '+str(r['post_number'])+' '+r['title']+'\n'+r['url']+'\n'+json.dumps(r['hits'],ensure_ascii=False)+'\n'+r['body']+'\n')
 (OUT/'review_candidates.txt').write_text('\n'.join(lines),encoding='utf-8')
 print('Candidate posts',len(rows),'topics',len({r['topic_id']for r in rows}),flush=True)
 print('\n'.join(str(r['topic_id'])+' / '+str(r['post_number'])+' '+r['title']+' '+', '.join(h['motor']['db_label']for h in r['hits'])for r in sorted(rows,key=lambda r:r['topic_id'])),flush=True)
if __name__=='__main__':main()
