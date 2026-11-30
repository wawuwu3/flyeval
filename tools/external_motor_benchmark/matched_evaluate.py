from matched_research import *
import evaluate as engine
from collections import Counter
def mission_for(r,mode):
 t=r['evaluation'];key=f"{t['axes']}:{t['props_per_axis']},0,{t['weight_kg']},{t['time_min']},0,{t['purpose']},{t['battery_type']},{mode},0,2,2.4"
 return dict(key=key,weight_mode=0,input_weight_kg=t['weight_kg'],hover_time_min=t['time_min'],altitude_asl_m=0,purpose=t['purpose'],battery_type=t['battery_type'],database_mode=mode,aero_shape=2,aero_coef=2.4,source_condition=t,
  assumptions=['海拔未公开，使用0m标准环境；不是源场地复现','气动形状2/系数2.4为项目默认','未锁定源机架、桨、串数、容量；属于重新设计条件下电机复现','未将答案电机传入引擎','源未明示电池化学体系时按LiPo运行，标记为假设','非厂家悬停条件任务只作航时代理或故障诊断测试，不计入悬停正确率'])
def main():
 engine.OUT=OUT;engine.mission_for=mission_for;(OUT/'runs').mkdir(exist_ok=True)
 cases=[json.loads(l)for l in (OUT/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
 runs=[]
 for r in cases:
  if not r['evaluation']:continue
  r['evaluation_tier']=r['evaluation']['tier']
  for mode in [0,9]:
   if r['coverage'][str(mode)]['covered']:runs.append(engine.run_one(r,mode))
 (OUT/'results.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2),encoding='utf-8')
 stats={}
 for mode in [0,9]:
  for tier in sorted({r['evaluation_tier']for r in runs}):
   rs=[r for r in runs if r['mode']==mode and r['evaluation_tier']==tier]
   stats[f'{mode}/{tier}']=dict(n=len(rs),success=sum(bool(r['success'])for r in rs),top1=sum(bool(r.get('top1_exact_motor'))for r in rs),top12=sum(bool(r.get('topk_exact_motor'))for r in rs),model_checks_pass=sum(bool(r.get('top1_model_checks_pass'))for r in rs),candidate_counts=dict(Counter(r.get('returned_candidates',0)for r in rs)))
 summary=dict(calls=len(runs),by_mode_and_tier=stats,engine_sha256=hashlib.sha256((engine.SITE/'php/selection_v2_engine.php').read_bytes()).hexdigest(),cases_sha256=hashlib.sha256((OUT/'cases.jsonl').read_bytes()).hexdigest(),time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),interpretation='Top1/Top12是原装电机型号复现率，不是物理正确率；只有厂家悬停条件可作为悬停输入，其他分层独立报告。')
 (OUT/'evaluation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
