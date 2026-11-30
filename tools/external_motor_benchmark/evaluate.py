"""Run the unchanged local PHP selector, with source identity withheld from inputs."""
import argparse,concurrent.futures,hashlib,json,os,re,subprocess,time
from pathlib import Path
from collections import Counter

SITE=Path(__file__).resolve().parents[2]
OUT=SITE.parent/'output/uav-motor-benchmark-20261023'
PHP=Path(r'C:\wamp\bin\php\php5.5.12\php.exe')
RUNNER=Path(__file__).with_name('run_engine.php')

def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def canon(s):return re.sub(r'[^A-Z0-9.]','',str(s).upper())
def brand(s):
 s=canon(s or '')
 return {'TMOTOR':'TMOTOR','IFLIGHT':'IFLIGHT','BETAFPV':'BETAFPV'}.get(s,s)
def model(s):
 s=re.sub(r'KV\s*\d+','',str(s),flags=re.I)
 return canon(re.sub(r'(?<![A-Za-z0-9])\d+\s*KV\b','',s,flags=re.I))
def db_identity(r):
 label=r.get('MotorModel',r.get('model',''))
 k=re.search(r'KV\s*(\d+)',label,re.I)or re.search(r'(?<![A-Za-z0-9])(\d+)\s*KV\b',label,re.I)
 kv=int(k.group(1))if k else r.get('kv')
 return brand(r.get('MotorBrand',r.get('brand'))),model(label),kv

def matches(expected,actual,include_kv=True):
 if expected.get('brand')is None:return False
 a=db_identity(actual)
 return brand(expected['brand'])==a[0] and model(expected['model'])==a[1] and (not include_kv or expected['kv']is not None and expected['kv']==a[2])

def php_call(arg,timeout=90):
 p=subprocess.run([str(PHP),str(RUNNER),arg],cwd=SITE,capture_output=True,timeout=timeout)
 if p.returncode:raise RuntimeError(f'PHP exit {p.returncode}: '+p.stderr.decode('utf-8',errors='replace')[:500])
 try:return json.loads(p.stdout.decode('utf-8-sig'))
 except ValueError:raise RuntimeError('Non-JSON PHP response: '+p.stdout.decode('utf-8',errors='replace')[:500])

def mission_for(r,mode):
 purpose={'入门训练':0,'科研开发':0,'科研教学':0,'视觉导航科研':7,'测绘巡检':7,'自由飞':2,'竞速':4,
  '远航FPV':0,'载荷飞行':1,'影视航拍':3,'微型高清航拍':3,'电影机搭载':3,'全景摄影':3,
  '单反航拍与载荷飞行':3,'重载运输与消防':6,'单反航拍':3,'水上运动拍摄':3}[r['use_category']]
 weight_mode=1 if r.get('input_weight_mode')=='payload' else 0
 w=r['payload_kg'] if weight_mode else r['allup_weight_kg']
 t=r['endurance_min']
 key=f"{r['axes']}:{r['props_per_axis']},{weight_mode},{w},{t},0,{purpose},{r['battery_type']},{mode},0,2,2.4"
 return dict(key=key,weight_mode=weight_mode,input_weight_kg=w,hover_time_min=t,altitude_asl_m=0,
  purpose=purpose,battery_type=r['battery_type'],database_mode=mode,aero_shape=2,aero_coef=2.4,
  assumptions=['标准环境海拔0m；源未公开试飞海拔','气动形状2及系数2.4为项目默认',
   '厂家用途映射为项目purpose编号','只输入重量、航时、构型、电池类别；不把答案电机型号传入选型器',
   '不锁定原机架、原桨、串数及电池容量；因此这是重新设计条件下的型号复现测试'])

def run_one(r,mode,force=False):
 mission=mission_for(r,mode);digest=hashlib.sha256(mission['key'].encode()).hexdigest()[:12]
 path=OUT/'runs'/f"{r['case_id']}_mode{mode}_{digest}.json"
 if path.exists()and not force:
  rec=json.loads(path.read_text(encoding='utf-8'));cs=rec.get('response',{}).get('candidates',[]);first=cs[0]if cs else None
  rec.update(top1_exact_motor=bool(first and matches(r['motor'],first['motor'])),
   topk_exact_motor=any(matches(r['motor'],c['motor'])for c in cs),
   top1_motor_family=bool(first and matches(r['motor'],first['motor'],False)),
   topk_motor_family=any(matches(r['motor'],c['motor'],False)for c in cs))
  rec['top1_prop_exceeds_source_wheelbase']=bool(first['propeller']['diameter_inch']*25.4>r['wheelbase_mm']) if r.get('wheelbase_mm')and first else None
  if r.get('wheelbase_mm'):rec['source_wheelbase_mm']=r['wheelbase_mm']
  else:rec.pop('source_wheelbase_mm',None)
  dump(path,rec);return rec
 start=time.perf_counter()
 try:
  response=php_call(mission['key']);cs=response.get('candidates',[])
  first=cs[0]if cs else None
  rec=dict(case_id=r['case_id'],mode=mode,evaluation_tier=r['evaluation_tier'],request=mission,
   success=response.get('success',False),warning=response.get('warning'),error=response.get('error'),
   returned_candidates=len(cs),elapsed_ms=round((time.perf_counter()-start)*1000,2),response=response,
   reference_motor=r['motor'],top1_exact_motor=bool(first and matches(r['motor'],first['motor'])),
   topk_exact_motor=any(matches(r['motor'],c['motor'])for c in cs),
   top1_motor_family=bool(first and matches(r['motor'],first['motor'],False)),
   topk_motor_family=any(matches(r['motor'],c['motor'],False)for c in cs))
  # This checks only the selector's own predictions, not independent flight evidence.
  def checks(c):
   return dict(hover=c['aircraft']['hover_time_min']>=mission['hover_time_min']*.98,
    nonnegative_mass_budget=c['aircraft']['payload_margin_kg']>=0,
    weight_matches=mission['weight_mode']!=0 or abs(c['aircraft']['total_weight_kg']-mission['input_weight_kg'])<=.02,
    thrust_ratio_gt_one=c['performance']['thrust_weight_ratio']>1)
  rec['top1_model_checks']=checks(first)if first else None
  rec['top1_model_checks_pass']=bool(first and all(checks(first).values()) and not response.get('warning'))
  # A necessary geometry bound only: a prop larger than the whole stated wheelbase
  # cannot fit the published multirotor footprint. Not a full mechanical fit proof.
  if r.get('wheelbase_mm')and first:
   rec['top1_prop_exceeds_source_wheelbase']=first['propeller']['diameter_inch']*25.4>r['wheelbase_mm']
   rec['source_wheelbase_mm']=r['wheelbase_mm']
  else:rec['top1_prop_exceeds_source_wheelbase']=None
 except Exception as e:
  rec=dict(case_id=r['case_id'],mode=mode,evaluation_tier=r['evaluation_tier'],request=mission,
   success=False,exception=str(e),elapsed_ms=round((time.perf_counter()-start)*1000,2))
 dump(path,rec)
 print(json.dumps({k:rec.get(k)for k in ['case_id','mode','success','returned_candidates','top1_exact_motor','topk_exact_motor','elapsed_ms','exception']}),flush=True)
 return rec

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--force',action='store_true');args=ap.parse_args()
 cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
 (OUT/'runs').mkdir(exist_ok=True)
 catalog=php_call('catalog');dump(OUT/'database_catalog.json',catalog)
 coverage=[]
 for r in cases:
  rec=dict(case_id=r['case_id'],reference_motor=r['motor'],identity_complete=r['motor']['brand']is not None and r['motor']['kv']is not None)
  for mode in ['0','9']:
   hits=[d for d in catalog[mode]if matches(r['motor'],d)]
   fam=[d for d in catalog[mode]if matches(r['motor'],d,False)]
   rec['mode'+mode]=dict(exact_motor_covered=bool(hits),family_covered=bool(fam),matches=hits,
    missing_reason='identity_incomplete'if not rec['identity_complete'] else 'not_in_catalog'if not hits else None)
  coverage.append(rec)
 dump(OUT/'coverage.json',coverage)
 jobs=[(r,m)for r in cases if r['evaluation_tier']in ['source_hover_with_standard_environment','exploratory_flight_time_or_condition_proxy']for m in [0,9]]
 # Sequential: stable request timing and no excess local database load.
 runs=[run_one(r,m,args.force)for r,m in jobs]
 dump(OUT/'results.json',runs)
 byid={r['case_id']:r for r in cases}
 summary=dict(cases=len(cases),platforms=len({r['platform_group']for r in cases}),
  case_tiers=dict(Counter(r['evaluation_tier']for r in cases)),usage_counts=dict(Counter(r['use_category']for r in cases)),
  identities_complete=sum(r['identity_complete']for r in coverage),coverage={},evaluations={},
  engine_sha256=hashlib.sha256((SITE/'php/selection_v2_engine.php').read_bytes()).hexdigest(),
  runner_sha256=hashlib.sha256(RUNNER.read_bytes()).hexdigest(),
  cases_sha256=hashlib.sha256((OUT/'cases.jsonl').read_bytes()).hexdigest(),
  database_catalog_sha256=hashlib.sha256((OUT/'database_catalog.json').read_bytes()).hexdigest(),
  time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 for mode in [0,9]:
  cr=[r for r in coverage if r['identity_complete']]
  summary['coverage'][str(mode)]=dict(combinations=len(catalog[str(mode)]),
   motor_models=len({(r['MotorBrand'],r['MotorModel'])for r in catalog[str(mode)]}),
   exact_hits=sum(r['mode'+str(mode)]['exact_motor_covered']for r in coverage),denominator_all_cases=len(cases),
   denominator_complete_identity=len(cr),family_hits=sum(r['mode'+str(mode)]['family_covered']for r in coverage))
  for tier in ['source_hover_with_standard_environment','exploratory_flight_time_or_condition_proxy']:
   rs=[r for r in runs if r['mode']==mode and r['evaluation_tier']==tier]
   covids={r['case_id']for r in coverage if r['mode'+str(mode)]['exact_motor_covered']}
   summary['evaluations'][f'{mode}/{tier}']=dict(n=len(rs),success=sum(bool(r['success'])for r in rs),
    top1_hits=sum(bool(r.get('top1_exact_motor'))for r in rs),topk_hits=sum(bool(r.get('topk_exact_motor'))for r in rs),
    known_motor_covered_n=sum(r['case_id']in covids for r in rs),
    model_checks_pass=sum(bool(r.get('top1_model_checks_pass'))for r in rs),
    geometry_checked_n=sum(r.get('top1_prop_exceeds_source_wheelbase')is not None for r in rs),
    geometry_necessary_bound_fail=sum(r.get('top1_prop_exceeds_source_wheelbase')is True for r in rs),
    returned_candidate_counts=dict(Counter(r.get('returned_candidates',0)for r in rs)))
 dump(OUT/'summary.json',summary)
 print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
