"""Consistency checks for the delivered evidence and evaluation denominators."""
import hashlib,json
from pathlib import Path
from evaluate import matches,db_identity
OUT=Path(__file__).resolve().parents[3]/'output/uav-motor-benchmark-20261023'
cs=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
cv=json.loads((OUT/'coverage.json').read_text(encoding='utf-8'))
rs=json.loads((OUT/'results.json').read_text(encoding='utf-8'))
s=json.loads((OUT/'summary.json').read_text(encoding='utf-8'))
assert len(cs)==100 and len({x['case_id']for x in cs})==100
assert len({r['platform_group']for r in cs})==93
assert len(rs)==38 and len({(r['case_id'],r['mode'])for r in rs})==38
assert sum(x['identity_complete']for x in cv)==77
assert s['cases_sha256']==hashlib.sha256((OUT/'cases.jsonl').read_bytes()).hexdigest()
byid={r['case_id']:r for r in cs}
for r in cs:
 assert r['source']['url'].startswith('https://')
 assert r['source']['motor_evidence']
 assert hashlib.sha256((OUT/'sources'/r['source']['cache_file']).read_bytes()).hexdigest()==r['source']['sha256']
 assert r['motor']['count']==r['axes']*r['props_per_axis']
 assert r['wheelbase_mm']is None or r['wheelbase_mm']>=60
for r in rs:
 c=byid[r['case_id']]
 assert r['success']and len(r['response']['candidates'])==12
 assert r['request']['input_weight_kg']>=.5
 assert r['request']['weight_mode']==(1 if c.get('input_weight_mode')=='payload'else 0)
 assert r['topk_exact_motor']==any(matches(c['motor'],a['motor'])for a in r['response']['candidates'])
 assert r['evaluation_tier']==c['evaluation_tier']
for mode in [0,9]:
 for tier in ['source_hover_with_standard_environment','exploratory_flight_time_or_condition_proxy']:
  subset=[r for r in rs if r['mode']==mode and r['evaluation_tier']==tier]
  v=s['evaluations'][f'{mode}/{tier}']
  assert len(subset)==v['n']
  assert sum(r['top1_model_checks_pass']for r in subset)==v['model_checks_pass']
  assert sum(r['topk_exact_motor']for r in subset)==v['topk_hits']
assert db_identity({'MotorBrand':'T-MOTOR','MotorModel':'MN4014 KV330'})==('TMOTOR','MN4014',330)
assert not matches({'brand':'T-MOTOR','model':'MN6007','kv':320},{'MotorBrand':'T-MOTOR','MotorModel':'MN6007 II KV320'})
assert not matches({'brand':'T-MOTOR','model':'MN4014','kv':330},{'MotorBrand':'T-MOTOR','MotorModel':'MN4014 KV400'})
print('Verified: 100 source-backed configurations; 38 actual responses; source hashes, identities, units and metric denominators agree.')
