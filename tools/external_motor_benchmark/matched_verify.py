from matched_research import *
from evaluate import matches,db_identity
def main():
 cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
 summary=json.loads((OUT/'collection_summary.json').read_text(encoding='utf-8'));ev=json.loads((OUT/'evaluation_summary.json').read_text(encoding='utf-8'));runs=json.loads((OUT/'results.json').read_text(encoding='utf-8'));cat=json.loads((OUT/'database_catalog.json').read_text(encoding='utf-8'))
 assert len(cases)==len({r['case_id']for r in cases})==119
 assert sum(r['main_sample']for r in cases)==summary['main_cases']==98
 assert sum(r['main_sample']and r['coverage']['0']['covered']for r in cases)==summary['main_default_covered']==67
 assert sum(bool(r['evaluation'])for r in cases)==7
 verified=set();byid={r['case_id']:r for r in cases}
 for r in cases:
  for mode in ['0','9']:
   actual=all(any(matches(g,d)for d in cat[mode])for g in r['motor_groups'])
   assert actual==r['coverage'][mode]['covered'],r['case_id']
  assert r['coverage']['9']['covered']
  for e in r['evidence']:
   s=e['source'];p=Path(s['path']);assert p.exists();assert hashlib.sha256(p.read_bytes()).hexdigest()==s['sha256'];verified.add(str(p))
   if '/discuss.ardupilot.org/'in s['url']:
    raw=json.loads(p.read_text(encoding='utf-8'));post=next(p for p in raw['post_stream']['posts']if p['post_number']==e['post']);body=clean(html.fromstring('<div>'+post['cooked']+'</div>'));assert e['quote']in body,(r['case_id'],e)
   elif r['primary_topic_id']=='PX4-FALCON':assert e['quote']in p.read_text(encoding='utf-8')
 assert len(runs)==ev['calls']==12
 for run in runs:
  r=byid[run['case_id']];assert r['coverage'][str(run['mode'])]['covered'];assert run['success'];assert run['returned_candidates']==len(run['response']['candidates'])==12
  assert run['request']['source_condition']==r['evaluation']
  cs=run['response']['candidates'];assert run['top1_exact_motor']==matches(r['motor'],cs[0]['motor']);assert run['topk_exact_motor']==any(matches(r['motor'],c['motor'])for c in cs)
 assert ev['cases_sha256']==hashlib.sha256((OUT/'cases.jsonl').read_bytes()).hexdigest()
 assert ev['engine_sha256']==hashlib.sha256((ROOT/'rflysim.com/php/selection_v2_engine.php').read_bytes()).hexdigest()=='025f8abce75f0243591f5d3c8ddf3f137b8daf83319e013f7afe11612372e9e6'
 proof=dict(cases=len(cases),main_cases=summary['main_cases'],main_default=summary['main_default_covered'],evidence_files_verified=len(verified),actual_calls_verified=len(runs),engine_unchanged=True,verified_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 (OUT/'verification.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(proof,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
