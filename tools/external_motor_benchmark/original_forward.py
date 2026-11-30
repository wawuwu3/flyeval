"""Source configurations and displayed Agent designs through the same forward API."""
import json,subprocess,hashlib,time,re,sys
from pathlib import Path
from evaluate import PHP
sys.stdout.reconfigure(encoding='utf8')
ROOT=Path(__file__).resolve().parents[3]
SITE=ROOT/'rflysim.com';OUT=ROOT/'output/uav-motor-db-matched-20261023';AG=OUT/'agent';RUNS=AG/'forward'
SPECS={
 'DBM-003':dict(cells=6,capacity=10000,prop='Gemfan 1555 Carbon Fiber（15×5.5）',frame=650,battery_mass=1.2,exact_props=[],quote='Gemfan 1555 Carbon Fiber Propellers (4 pcs); 30 min (Hover with 6S 10000 mAh Battery, no additional payload); 10000mAh 1200 gram battery',note='原桨 Gemfan 1555 不在该电机的库内组合；只计算同电机、同 KV、同 6S、同容量下库内替代桨的结果范围，不是原桨预测。'),
 'DBM-016':dict(cells=4,capacity=10000,prop='12×4.5，品牌未公开',frame=850,exact_props=[],quote='8 x T-motor MN3110 with 12" x 4.5 props (700 kv); 4s 10000 mAh batt; AUW: 2670 g',note='原 12×4.5 桨不在同电机 4S 库内；范围由库内替代桨产生。来源约 10 分钟是 AutoTune 至电池 failsafe 的片段。'),
 'DBM-020':dict(cells=6,capacity=8000,prop='T-Motor 15×5 CF',frame=0,exact_props=['T-MOTOR 15*5CF','T-MOTOR 15X5CF'],quote='T-Motor MN3508 380KV motors; T-Motor 15x5 CF props; Multistar 8000mAh 6S battery; 2500g AUW',note='原电机、KV、6S、15×5 CF 桨和 8000mAh 容量可匹配；机架尺寸未公开。来源的 10 分钟是出现过热的悬停片段，不能作为电池耗尽航时。'),
 'DBM-046':dict(cells=4,capacity=5200,prop='Master Airscrew 10×4.5',frame=500,exact_props=[],quote='SunnySky X2212-13 980kv; Master Airscrew 10x4.5; Titan 5200mAh 4S Lithium Ion; AUW 1220g',note='原 Master Airscrew 10×4.5 桨不在库；库内 APC/GWS/9450 组合仅作替代桨估算。来源是 25+ 分钟普通飞行。'),
 'DBM-054':dict(cells=4,capacity=10400,prop='Carbon Fiber 13×5.5，品牌未公开',frame=680,exact_props=[],quote='SunnySky X4108S 690kv; Props Carbon Fiber 13" 5.5"; Battery 4S 10400mAh; AUW = ~2.9Kg',note='原 13×5.5 CF 桨不在库；库内 APC 11×4.7 / 12×3.8 / 14×4.7 仅作替代桨估算。来源约 18 分钟为安全普通飞行航时。'),
 'DBM-073':dict(cells=6,capacity=22000,prop='24×7.2，品牌未公开',frame=1026,exact_props=['T-MOTOR P24X7.2 CF'],quote='T-Motor Antigravity MN7005 KV230; Propellers: 24x7.2in; Weight: 6500gr; Battery: 6s 22000mAh; Duration: 57min',note='按相同声明型号、KV、串数及桨尺寸匹配库内 MN7005 曲线；原桨品牌未公开，Antigravity 同代曲线未独立确认，属于按声明参数的预测。57 分钟为普通飞行时长。'),
 'DBM-116':dict(cells=12,capacity=None,prop='29×9.5，品牌未公开',frame=1570,exact_props=[],quote='HEXA/X, ~25 kg AUW, 1570 mm wheelbase, T-Motor MN801S 120KV, 29x9.5" props, 2x12S 40Ah',note='该 KV 库内仅有 13S，原文为 12S；2×12S 40Ah 的接法及容量口径未披露，不能确定总容量。不替换成 13S 或擅定 80000mAh，原配置不输出预测。'),
}
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def run(payload):
 digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:18];dest=RUNS/(digest+'.json')
 if dest.exists():return json.loads(dest.read_text(encoding='utf8'))
 start=time.perf_counter();proc=subprocess.run([str(PHP),str(Path(__file__).with_name('run_forward.php'))],input=json.dumps(payload).encode(),capture_output=True,cwd=SITE,timeout=90)
 try:response=json.loads(proc.stdout.decode('utf-8-sig'))
 except Exception:raise RuntimeError('Non-JSON forward response: '+proc.stdout.decode('utf8',errors='replace')[:300])
 rec=dict(request=payload,response=response,elapsed_ms=round((time.perf_counter()-start)*1000),created_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),artifact='agent/forward/'+dest.name)
 save(dest,rec);return rec
def request(cells,capacity,weight,frame,axes,battery_type,brand,model,prop,battery_mass=None):
 p=dict(action='calculate',frame={4:'QUAD',6:'HEXA',8:'OCTO'}[axes],weight_mode=0,weight=weight,frame_size_mm=frame,aero_shape='2',aero_custom=2.4,altitude=0,temperature=25,aux_current=.6,battery_capacity=capacity,battery_type=battery_type,battery_weight=''if battery_mass is None else battery_mass,brand=brand,model=model,voltage=cells,prop=prop)
 return p
def metrics(rec):
 if not rec['response'].get('success'):return dict(success=False,error=rec['response'].get('message'))
 r=rec['response']['result'];v=r['hover_perf']['battery_voltage_v'];a=r['hover_current_total_a']
 return dict(success=True,hover_time_min=r['hover_time_min'],normal_time_min=r['overall_perf']['normal_time_min'],current_a=a,hover_electrical_power_w=round(v*a,1),hover_operating_voltage_v=v,thrust_ratio=r['thrust_ratio'],hover_throttle_pct=r['hover_throttle_pct'],battery_capacity_mah=r['battery_capacity_mah'],battery_cells=r['battery_cells'],battery_mass_kg=r['battery_mass_kg'],total_weight_kg=r['total_weight_kg'],max_speed_ms=r['basic_info']['max_speed_ms'],estimated_range_km=r['basic_info']['range_km'],remaining_load_kg=r['basic_info']['remaining_load_kg'],curve_points=r['model_detail']['uavprop_points_matched'],curve_source=r['overall_perf']['forward_curve_source'],safety_warnings=r['safety_warnings'],notices=r['notices'],warnings=r['warnings'])
def main():
 RUNS.mkdir(parents=True,exist_ok=True)
 cases={c['case_id']:c for c in map(json.loads,(OUT/'cases.jsonl').read_text(encoding='utf8').splitlines())}
 compared=json.loads((AG/'comparison.json').read_text(encoding='utf8'))
 result=[]
 for row in compared['rows']:
  cid=row['case_id'];c=cases[cid];t=c['evaluation'];sp=SPECS[cid];bat='liion'if t['battery_type']==2 else'lipo'
  rec=dict(case_id=cid,source_url=t['source_url'],source_spec=sp,source_condition=t,source_tier=t['tier'],original=[],agent=[])
  options=[x for x in c['coverage']['9']['matches']if int(float(x['VoltageV']))==sp['cells']]
  eligible=[x for x in options if x['PropModel']in sp['exact_props']]
  rec['original_mode']='source_parameters'if eligible else'substitute_prop_range'if options and sp['capacity']else'unavailable'
  for combo in (eligible or options)if sp['capacity']else[]:
   p=request(sp['cells'],sp['capacity'],t['weight_kg'],sp['frame'],t['axes'],bat,combo['MotorBrand'],combo['MotorModel'],combo['PropModel'],sp.get('battery_mass'))
   response=run(p);rec['original'].append(dict(combo=combo,artifact=response['artifact'],metrics=metrics(response)))
  for s in row['selected']:
   cand=s['candidate'];b=cand['battery'];a=cand['aircraft'];m=cand['motor']
   # Reproduce the Agent's own design, including its own frame and battery.
   # Battery mass is estimated by the forward evaluator, as in the UI link.
   p=request(m['voltage_s'],b['capacity_mah'],a['total_weight_kg'],a['frame_mm'],t['axes'],b['type'],m['brand'],m['model'],cand['propeller']['model'])
   response=run(p);rec['agent'].append(dict(profile=s['profile'],candidate=cand,artifact=response['artifact'],metrics=metrics(response)))
  result.append(rec);print(cid,rec['original_mode'],[(x['metrics'].get('hover_time_min'),x['combo']['PropModel'])for x in rec['original']],flush=True)
 summary=dict(cases=len(result),source_parameter_cases=sum(x['original_mode']=='source_parameters'for x in result),substitute_prop_cases=sum(x['original_mode']=='substitute_prop_range'for x in result),unavailable_cases=sum(x['original_mode']=='unavailable'for x in result),agent_designs=sum(len(x['agent'])for x in result),unique_forward_calls=len({x['artifact']for r in result for x in r['original']+r['agent']}),assumptions=['统一海拔0m、气温25℃、外形一般/系数2.4、机载附加电流0.6A','电池可用比例、电压下垂、内阻等按项目正向模型默认；原文未给出的电池化学体系按此前LiPo假设','原机与Agent分别使用各自的桨、电压、电池容量、机架，比较不代表同电量或同尺寸最优性','电池质量仅X650有来源1.2kg，其余按模型估算；Agent方案沿用评估页面默认按模型估算','同品牌型号即可命中的评测口径继续保留；实际性能预测仍必须使用具体KV、电压、桨和电池'],model_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [SITE/'php/EnduranceEval.php',SITE/'php/battery_profiles.php',SITE/'php/aero_profiles.php']})
 allruns=[x for r in result for x in r['original']+r['agent']]
 summary.update(successful_results=sum(x['metrics']['success']for x in allruns),detailed_curve_results=sum(x['metrics'].get('curve_points',0)>0 for x in allruns),agent_safety_warning_designs=sum(bool(x['metrics'].get('safety_warnings'))for r in result for x in r['agent']),original_safety_warning_results=sum(bool(x['metrics'].get('safety_warnings'))for r in result for x in r['original']))
 save(AG/'forward-comparison.json',dict(summary=summary,rows=result))
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
