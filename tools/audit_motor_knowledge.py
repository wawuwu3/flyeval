"""Check provenance isolation, DB readback and the read-only PHP endpoint."""
import json,sys,subprocess,hashlib,sqlite3,os
from pathlib import Path
from collections import Counter
from collect_motor_knowledge import OUT,BASE,Database,save,sha

def main():
 links=json.loads((OUT/'motor-source-links.json').read_text(encoding='utf-8'))
 evidence=json.loads((OUT/'compatibility-evidence.json').read_text(encoding='utf-8'))
 coverage=json.loads((OUT/'coverage.json').read_text(encoding='utf-8'))
 sourcefiles=list((OUT/'documents').glob('*.json'))
 docs={}
 for f in sourcefiles:
  d=json.loads(f.read_text(encoding='utf-8'));docs[d['id']]=d
 scopes={(l['motor_num'],l['source_id']):l['scope']for l in links}
 assert len({e['id']for e in evidence})==len(evidence)
 for e in evidence:
  assert scopes.get((e['motor_num'],e['source_id']))=='exact_variant',e['id']
  assert e['source_id']in docs
  assert e['source_url']==docs[e['source_id']]['url']
  assert e['status']=='source_explicit_not_independently_validated'
  if e['kind']=='explicit_specification':assert e['value_text']and any(c.isdigit()for c in e['value_text'])
 checks={'evidence_isolated_to_exact_variants':True,'no_duplicate_evidence_ids':True,'evidence_count':len(evidence),'coverage_count':len(coverage)}
 db=Database()
 for name,query in {
  'orphan_evidence_sources':"SELECT COUNT(*)FROM motor_compatibility_evidence e LEFT JOIN motor_knowledge_source s ON s.source_id=e.source_id WHERE s.source_id IS NULL;",
  'orphan_evidence_motors':"SELECT COUNT(*)FROM motor_compatibility_evidence e LEFT JOIN motor m ON m.num=e.motor_num WHERE m.num IS NULL;",
  'nonexact_evidence_links':"SELECT COUNT(*)FROM motor_compatibility_evidence e LEFT JOIN motor_knowledge_link l ON l.motor_num=e.motor_num AND l.source_id=e.source_id WHERE l.source_id IS NULL OR l.match_scope<>'exact_variant';"
 }.items():
  n=int(db.query(query)[0]);assert n==0,(name,n);checks[name]=n
 # Raw-body hashes were computed for every download before its manifest was
 # atomically saved. Independently read a sample of each document class here.
 sample=[]
 for predicate in [lambda d:d['kind']=='product'and'kdedirect.com'in d['url'],lambda d:d['kind']=='product'and'scorpionsystem.com'in d['url'],lambda d:d['kind']=='technical_attachment',lambda d:d['raw_path'].endswith('.pdf')and'KDE'in d['title'],lambda d:d['raw_path'].endswith('.pdf')and'Anleitung'in d['title']]:
  d=next((d for d in docs.values()if predicate(d)),None)
  if d:
   assert sha(Path(d['raw_path']).read_bytes())==d['sha256'];sample.append(d['url'])
 checks['independent_raw_hash_samples']=sample
 php=Path(r'C:\wamp\bin\php\php5.5.12\php.exe')
 endpoint=BASE/'rflysim.com/php/MotorKnowledge.php'
 def api(params,path=endpoint):
  pairs=','.join(json.dumps(str(k))+'=>'+json.dumps(str(v))for k,v in params.items())
  source='$_GET=array('+pairs+');require '+json.dumps(path.as_posix())+';'
  env=dict(os.environ)
  env.setdefault('RFLYSIM_DB_HOST','127.0.0.1')
  env.setdefault('RFLYSIM_DB_USER','root')
  env['RFLYSIM_DB_PASSWORD']=env.get('RFLYSIM_DB_PASSWORD')or'__EMPTY__'
  env.setdefault('RFLYSIM_DB_NAME',db.name)
  result=subprocess.run([str(php),'-r',source],capture_output=True,timeout=25,env=env)
  if result.returncode:raise RuntimeError('PHP API execution failed')
  try:return json.loads(result.stdout.decode('utf-8-sig'))
  except ValueError:raise RuntimeError('PHP API did not return clean JSON')from None
 good=next(c for c in coverage if c['brand']=='KDEDirect'and'1806'in c['model']and c['exact_variant_sources'])
 response=api({'motor_num':good['motor_num']})
 assert response['ok']and response['evidence']and response['sources']
 assert response['motor']['num']==good['motor_num']
 assert any(e['category']=='battery'for e in response['evidence'])
 search=api({'q':'KDE1806','limit':10});assert search['ok']and search['items']
 invalid=api({'motor_num':"1' OR 1=1"});assert invalid['ok']is False
 limited=api({'limit':999});assert limited['limit']==50 and len(limited['items'])<=50
 checks['php_api']={'model_detail':True,'model_search':True,'invalid_id_rejected':True,'limit_capped':True,'sample_motor_num':good['motor_num']}
 c=sqlite3.connect(OUT/'crawl.sqlite3')
 unavailable=[dict(zip(['url','kind','state','reason'],r))for r in c.execute("SELECT url,kind,state,detail FROM urls WHERE state<>'ok' ORDER BY state,url")]
 assert not any(r['state']=='pending'for r in unavailable)
 save(OUT/'unavailable-sources.json',unavailable)
 checks['all_discovered_urls_processed']=True
 checks['source_url_states']=dict(c.execute('SELECT state,COUNT(*)FROM urls GROUP BY state'))
 save(OUT/'quality-audit.json',checks);print(json.dumps(checks,ensure_ascii=False),flush=True)
 with(OUT/'补充报告.md').open('a',encoding='utf-8')as f:
  f.write('\n数据库与质量核验：详见 `database-verification.json`、`quality-audit.json`。原始五张表内容摘要均与操作前一致；证据没有关联到KV/版本未核实的产品记录。失败链接及具体原因见 `unavailable-sources.json`。\n')
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');main()
