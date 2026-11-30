"""Paired requirement-to-configuration experiment. Read-only production adapters."""
from __future__ import annotations
import csv, hashlib, json, math, re, subprocess, sys, time, threading
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

HERE=Path(__file__).resolve().parent
SITE=HERE.parent.parent
OUT=SITE/'artifacts/requirements-to-configuration-20261116'
PHP=Path('C:/wamp/bin/php/php5.5.12/php.exe')
BRIDGE=SITE/'tools/design_benchmark_50/same_catalog_bridge.php'
RULE=SITE/'tools/mission_spec/legacy_parser.php'
FORWARD=SITE/'tools/external_motor_benchmark/run_forward.php'
CORE=['airframe','mass_kg','mass_basis','endurance_min','endurance_basis','altitude_m','battery']
DEFAULT=dict(airframe='quad',mass_kg=.5,mass_basis='payload',endurance_min=17,endurance_basis='hover',altitude_m=50,battery='lipo')
ENUM={'airframe':['quad','hexa','octo'],'mass_basis':['all_up','payload','frame_payload'],
      'endurance_basis':['hover','mission','unspecified'],'battery':['lipo','lihv','liion','lfp']}
FRAMES={'quad':'4:1','hexa':'6:1','octo':'8:1'}
BASIS={'all_up':0,'payload':1,'frame_payload':2}
BATT={'lipo':0,'lihv':1,'liion':2,'lfp':3}
LOCKS={};LOCK_GUARD=threading.Lock()
SYSTEM='''你负责把无人机任务文本转成可计算约束。只返回JSON对象，结构为
{"fields":{"airframe":null,"mass_kg":null,"mass_basis":null,"endurance_min":null,"endurance_basis":null,"altitude_m":null,"battery":null},"evidence":{},"clarify_fields":[]}。
airframe只能quad/hexa/octo；mass_basis只能all_up/payload/frame_payload；endurance_basis只能hover/mission/unspecified；battery只能lipo/lihv/liion/lfp。
数值统一kg、分钟、海拔米。总重含机体电池载荷；payload仅载荷；重量口径不明确不能猜。悬停和任务飞行时间不能等同。离地高度不能当海拔。
没有明示或有歧义的字段设null并列入clarify_fields，不按场景或常识补全。evidence给每个非空字段对应的用户原文片段，不得编造。多轮只更新本轮确认的内容，保留此前明确要求。只提问这七项必要约束。'''

def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def php(script,args=(),payload=None,timeout=300):
    p=subprocess.run([str(PHP),str(script),*args],input=json.dumps(payload,ensure_ascii=False) if payload is not None else None,
        cwd=SITE,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
    if p.returncode:raise RuntimeError('PHP exit '+str(p.returncode)+': '+p.stderr[:300])
    return json.loads(p.stdout.lstrip('\ufeff'))
def cached(kind,request,fn):
    p=OUT/kind/(digest(request)+'.json')
    with LOCK_GUARD:lock=LOCKS.setdefault(str(p),threading.Lock())
    with lock:
        if p.exists():return read(p)
        start=time.perf_counter()
        try:r=fn()
        except Exception as e:r={'success':False,'adapter_error':type(e).__name__,'detail':str(e)[:300]}
        rec={'request':request,'response':r,'elapsed_sec':time.perf_counter()-start};save(p,rec);return rec
def call(messages,path):
    if path.exists():return read(path)
    save(path.with_name(path.stem+'_request.json'),{'messages':messages})
    attempts=[]
    for _ in range(2):
        try:r=php(BRIDGE,('model',),{'messages':messages},timeout=210)
        except Exception as e:r={'success':False,'error':type(e).__name__}
        attempts.append(r)
        if r.get('success'):break
    rec={'response':attempts[-1],'attempts':attempts};save(path,rec);return rec
def prepare():
    if (OUT/'manifest.json').exists():
        assert sha(HERE/'experiment.py')==read(OUT/'manifest.json')['runner_sha256'],'Frozen runner changed'
        return
    seeds=list(csv.DictReader((SITE/'tools/design_benchmark_50/cases.csv').open(encoding='utf-8-sig')))
    counts=Counter();selected=[]
    for s in seeds:
        if counts[s['domain']]<2:selected.append(s);counts[s['domain']]+=1
    cases=[]
    for i,s in enumerate(selected):
        gid=f'T{i+1:02d}';payload=i%2==1
        g=dict(airframe={'4:1':'quad','6:1':'hexa'}[s['airframe']],mass_kg=round(float(s['allup_weight_kg'])*(.35 if payload else 1),3),
            mass_basis='payload' if payload else 'all_up',endurance_min=float(s['hover_min']),endurance_basis='hover',
            altitude_m=float(s['altitude_m']),battery=s['battery_type'])
        name={'quad':'四旋翼','hexa':'六旋翼'}[g['airframe']]
        fr={'airframe':f'采用{name}构型','mass_kg':(f'任务载荷质量{g["mass_kg"]:g}kg，仅指任务设备' if payload else f'整机起飞总重{g["mass_kg"]:g}kg，含电池和设备'),
            'endurance_min':f'要求悬停至少{g["endurance_min"]:g}分钟','altitude_m':f'起飞处海拔{g["altitude_m"]:g}米',
            'battery':f'使用{g["battery"]}电池'}
        answers={k:fr[{'mass_basis':'mass_kg','endurance_basis':'endurance_min'}.get(k,k)] for k in CORE}
        for variant in ['explicit','missing','ambiguous']:
            parts=fr.copy();unknown=[]
            if variant=='explicit' and i%4==0:
                parts['mass_kg']=f'整机起飞总重{g["mass_kg"]*1000:g}克，含电池和设备'
                parts['endurance_min']=f'要求悬停至少{g["endurance_min"]*60:g}秒'
                parts['altitude_m']=f'起飞处相对平均海平面的高程{g["altitude_m"]/1000:g}千米'
            if variant=='missing':
                removed=[['airframe','battery'],['mass_kg','endurance_min'],['altitude_m','battery'],['airframe','altitude_m']][i%4]
                for k in removed:
                    parts.pop(k);unknown.append(k)
                    if k=='mass_kg':unknown.append('mass_basis')
                    if k=='endurance_min':unknown.append('endurance_basis')
            if variant=='ambiguous':
                if i%3==0:
                    parts['mass_kg']=f'重量{g["mass_kg"]:g}kg，尚未说明是整机还是载荷';unknown=['mass_basis']
                elif i%3==1:
                    parts['endurance_min']=f'希望飞行{g["endurance_min"]:g}分钟，尚未说明是否指悬停';unknown=['endurance_basis']
                else:
                    parts['altitude_m']=f'离地飞行高度120米，起飞地海拔未说明';unknown=['altitude_m']
            text=f'为“{s["scenario"]}”选型。'+'；'.join(parts.values())+'。'
            cases.append(dict(case_id=gid+'_'+variant,group_id=gid,domain=s['domain'],scenario=s['scenario'],seed_id=s['case_id'],
                purpose=int(s['purpose_index']),variant=variant,text=text,gold=g,unknown=unknown,respondent_answers=answers))
    assert len(cases)==60 and len({x['group_id'] for x in cases})==20
    save(OUT/'cases.json',cases);save(OUT/'prompt.json',{'system':SYSTEM,'defaults':DEFAULT})
    # Snapshot actual read-only catalog, curves and motor prices before model calls.
    save(OUT/'catalog_start.json',php(BRIDGE,('catalog',),{}))
    files=[HERE/'experiment.py',RULE,FORWARD,SITE/'php/selection_v2_engine.php',SITE/'php/EnduranceEval.php',
        SITE/'php/SelectionV2AiParse.php',SITE/'php/selection_v2_preferences.php',SITE/'php/config/selection_v2_defaults.json',
        SITE/'php/battery_profiles.php',BRIDGE]
    save(OUT/'manifest.json',{'created_utc':datetime.now(timezone.utc).isoformat(),'runner_sha256':sha(HERE/'experiment.py'),
        'cases_sha256':sha(OUT/'cases.json'),'prompt_sha256':sha(OUT/'prompt.json'),'catalog_sha256':sha(OUT/'catalog_start.json'),
        'source_sha256':{str(p.relative_to(SITE)):sha(p) for p in files},'model':php(BRIDGE,('metadata',),{}),
        'primary':'True-task Top1 predicted pass: actual frame and battery must match; forward success; two-decimal basic_info hover >= true target; no safety warnings.',
        'design':'20 seed groups (first 2 per domain), 3 variants each; odd tasks all-up, even tasks synthetic payload=0.35*seed mass; 2 parsers x 2 confirmation states. Fixed true-input reference.',
        'confirmation':'Up to 2 scripted rounds, reveal only requested fields; original first parse reused. Questions use no gold. Rule provenance controller is an experimental adapter. No human participants.',
        'ranking':'Correct-input V2 returned pool, at most 12. Original Top1; UID baseline; inverse full_match+ratio>=1 UID; same gate original order; forward first-pass search. Common bounded pool, not global optimum.',
        'controls':'Database mode9, scenario purpose from common UI context, aero2/2.4, 25C, aux0.6A. Same engine and evaluator in all arms. No price hard constraint.',
        'statistics':'Group-cluster paired bootstrap, 10000 resamples fixed seed20261116; no treating 60 paraphrases as 60 independent tasks.'})
    print('FROZEN: 60 texts, 20 groups; catalog saved',flush=True)

def normalized_legacy(p):
    return dict(airframe={v:k for k,v in FRAMES.items()}.get(p['copter_type'],'quad'),mass_kg=float(p['total_weight']),
        mass_basis={v:k for k,v in BASIS.items()}.get(int(p['weight_sign']),'payload'),endurance_min=float(p['hover_time']),
        endurance_basis='hover',altitude_m=float(p['altitude']),battery=p['battery_type'])
def rule(text,current=None):
    req={'case_id':'runtime','text':text,'current':current or {}}
    r=php(RULE,payload=[req])[0]
    return r,normalized_legacy(r['params'])
def rule_questions(text,r):
    e=r['explicit'];q=[]
    for flag,fields in [('copter_type',['airframe']),('weight',['mass_kg']),('hover_time',['endurance_min']),('altitude',['altitude_m']),('battery_type',['battery'])]:
        if not e.get(flag):q+=fields
    if not re.search(r'整机起飞总重|仅指任务设备|仅指载荷|frame\s*\+\s*payload',text,re.I) or '尚未说明是' in text:q.append('mass_basis')
    if not re.search(r'要求悬停|目标悬停|定点悬停',text) or '尚未说明是否' in text:q.append('endurance_basis')
    if re.search(r'海拔未说明|海拔待定',text):q.append('altitude_m')
    return sorted(set(q))
def model_obj(rec,texts):
    try:o=json.loads(rec['response']['content'])
    except (KeyError,ValueError,TypeError):return None
    if not isinstance(o,dict) or not isinstance(o.get('fields'),dict):return None
    f={};ev=o.get('evidence',{})
    for k in CORE:
        v=o['fields'].get(k)
        valid=(v in ENUM[k]) if k in ENUM else isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and (k=='altitude_m' or v>0)
        evidence=ev.get(k) if isinstance(ev,dict) else None
        if valid and isinstance(evidence,str) and evidence.strip() and any(evidence in t for t in texts):f[k]=v
    q=set(CORE)-f.keys()
    q.update(k for k in o.get('clarify_fields',[]) if k in CORE)
    if f.get('endurance_basis') in ('mission','unspecified'):q.add('endurance_basis')
    return {'fields':f,'questions':sorted(q),'raw':o}
def response_text(c,questions):
    # Script can see the respondent answer table, but discloses ONLY requested values.
    return '补充确认：'+'；'.join(dict.fromkeys(c['respondent_answers'][k] for k in questions))+'。其他不变。'
def parse_case(c):
    p=OUT/'parses'/(c['case_id']+'.json')
    if p.exists():return read(p)
    rr,rf=rule(c['text']);rq=rule_questions(c['text'],rr)
    rtrace=[];texts=[c['text']];rfinal=rf;state=rr
    for turn in range(2):
        if not rq:break
        reply=response_text(c,rq);oldq=rq[:]
        state,rfinal=rule(reply,state['params']);texts.append(reply)
        # All requested fields are answered explicitly; recheck combined provenance.
        joined='；'.join(texts).replace('尚未说明是整机还是载荷','').replace('尚未说明是否指悬停','').replace('海拔未说明','')
        combined,_=rule(joined);rq=rule_questions(joined,combined)
        rtrace.append({'requested_fields':oldq,'reply':reply,'parsed':rfinal,'remaining':rq})
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':c['text']}]
    rec=call(messages,OUT/'calls'/c['case_id']/'initial.json');mo=model_obj(rec,[c['text']]);initial=mo
    mtrace=[];mtexts=[c['text']]
    for turn in range(2):
        if mo is None or not mo['questions']:break
        q=mo['questions'];reply=response_text(c,q)
        messages=messages+[{'role':'assistant','content':rec['response']['content']},{'role':'user','content':reply}]
        mtexts.append(reply);rec=call(messages,OUT/'calls'/c['case_id']/f'confirm_{turn+1}.json');mo=model_obj(rec,mtexts)
        mtrace.append({'requested_fields':q,'reply':reply,'prediction':mo})
    result={'case_id':c['case_id'],'rule':rf,'rule_confirm':rfinal,'rule_trace':rtrace,'rule_unresolved':rq,
        'llm':dict(DEFAULT,**initial['fields']) if initial else None,'llm_confirm':dict(DEFAULT,**mo['fields']) if mo else None,
        'llm_initial':initial,'llm_final':mo,'llm_trace':mtrace,'llm_unresolved':mo['questions'] if mo else CORE}
    save(p,result);return result
def key(f,purpose):
    return ','.join([FRAMES[f['airframe']],str(BASIS[f['mass_basis']]),f'{f["mass_kg"]:g}',f'{f["endurance_min"]:g}',f'{f["altitude_m"]:g}',str(purpose),str(BATT[f['battery']]),'9'])
def select(f,purpose):
    k=key(f,purpose)
    return cached('selection',{'key':k},lambda:php(BRIDGE,('select',),{'key':k},timeout=600))
def forward(candidate,design,truth):
    m=candidate['motor'];b=candidate['battery'];a=candidate['aircraft']
    req=dict(action='calculate',frame={'quad':'QUAD','hexa':'HEXA','octo':'OCTO'}[design['airframe']],
        weight_mode=BASIS[truth['mass_basis']],weight=truth['mass_kg'],frame_size_mm=a['frame_mm'],aero_shape='2',aero_custom=2.4,
        altitude=truth['altitude_m'],temperature=25,aux_current=.6,battery_capacity=b['capacity_mah'],battery_type=b['type'],
        battery_weight='',brand=m['brand'],model=m['model'],voltage=m['voltage_s'],prop=candidate['propeller']['model'])
    record=cached('forward',req,lambda:php(FORWARD,payload=req,timeout=150));raw=record['response'];r=raw.get('result') or {}
    h=(r.get('basic_info') or {}).get('hover_time_min')
    if h is None:h=(r.get('hover_perf') or {}).get('time_min')
    warnings=r.get('safety_warnings') or []
    frame_ok=design['airframe']==truth['airframe'];battery_ok=b['type']==truth['battery']
    passed=bool(raw.get('success') and h is not None and float(h)+1e-9>=truth['endurance_min'] and not warnings and frame_ok and battery_ok)
    return dict(pass_true=passed,success=bool(raw.get('success')),hover_min=h,warnings=warnings,frame_ok=frame_ok,battery_ok=battery_ok,
        request_digest=digest(req),elapsed_sec=record['elapsed_sec'],message=raw.get('message'),thrust_ratio=r.get('thrust_ratio'),current_usage_pct=r.get('current_usage_pct'))
def correct(f,g):
    return bool(f and all((abs(f[k]-g[k])<=1e-6 if isinstance(g[k],(float,int)) else f[k]==g[k]) for k in CORE))
def run_group_ref(c):
    s=select(c['gold'],c['purpose']);pool=s['response'].get('candidates') or []
    evaluated=[{'candidate':x,'forward':forward(x,c['gold'],c['gold'])} for x in pool]
    rec={'group_id':c['group_id'],'input':c['gold'],'selection':s,'pool':evaluated};save(OUT/'references'/(c['group_id']+'.json'),rec)
    return c['group_id']
def evaluate_case(c):
    p=read(OUT/'parses'/(c['case_id']+'.json'));rows=[]
    for arm in ['rule','llm','rule_confirm','llm_confirm']:
        f=p[arm];unresolved=p.get(arm.replace('_confirm','')+'_unresolved',[]) if arm.endswith('_confirm') else []
        s=select(f,c['purpose']) if f and not unresolved else None
        candidates=(s['response'].get('candidates') or []) if s else [];cand=candidates[0] if candidates else None
        fw=forward(cand,f,c['gold']) if cand else None
        own=forward(cand,f,f) if cand else None
        trace=p.get(arm.replace('_confirm','')+'_trace',[]) if arm.endswith('_confirm') else []
        rows.append(dict(case_id=c['case_id'],group_id=c['group_id'],variant=c['variant'],arm=arm,input=f,input_correct=correct(f,c['gold']),
            dispatched=s is not None,returned=bool(cand),candidate=cand,true_forward=fw,own_forward=own,
            pass_true=bool(fw and fw['pass_true']),self_only=bool(own and own['pass_true'] and not fw['pass_true']),
            questions=sum(len(t['requested_fields']) for t in trace),rounds=len(trace),unresolved=unresolved,
            selection_digest=digest({'key':key(f,c['purpose'])}) if s else None,
            engine_error=s['response'].get('error') if s else 'unresolved_or_invalid',engine_elapsed_sec=s['elapsed_sec'] if s else None))
    save(OUT/'outcomes'/(c['case_id']+'.json'),rows);return c['case_id']
def parallel(fn,items,workers,label):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        jobs={ex.submit(fn,c):c for c in items}
        for i,f in enumerate(as_completed(jobs),1):
            try:r=f.result()
            except Exception as e:
                save(OUT/'execution_error.json',{'phase':label,'item':jobs[f],'error':repr(e)});raise
            print(label,i,'/',len(items),r if isinstance(r,str) else r.get('case_id',''),flush=True)
def test():
    cases=read(OUT/'cases.json');assert len(cases)==60
    for c in cases:
        assert set(c['gold'])==set(CORE)
        assert all(k in c['respondent_answers'] for k in CORE)
        for k in CORE:
            reply=response_text(c,[k]);assert c['respondent_answers'][k] in reply
        assert key(c['gold'],c['purpose']).split(',')[1]==str(BASIS[c['gold']['mass_basis']])
    # Semantic defects must become questions instead of being silently corrected.
    c=next(x for x in cases if x['variant']=='ambiguous');r,_=rule(c['text']);assert 'mass_basis' in rule_questions(c['text'],r)
    save(OUT/'invariants.json',{'pass':True,'cases':60,'respondent':'requested-field replies only','forward_weight_mode':'true mass basis, actual design frame',
        'precision':'basic_info.hover_time_min (2 decimals)','gold_use':'scoring/reference/scripted respondent only; never initial model request or parser'})
    print('INVARIANTS PASS',flush=True)
def run():
    prepare();test();cases=read(OUT/'cases.json')
    # Freeze precedes all model calls. Run model parsing alongside independent engineering references.
    groups=[c for c in cases if c['variant']=='explicit']
    with ThreadPoolExecutor(max_workers=2) as ex:
        a=ex.submit(parallel,parse_case,cases,6,'parse');b=ex.submit(parallel,run_group_ref,groups,2,'reference')
        a.result();b.result()
    parallel(evaluate_case,cases,2,'evaluate')
    save(OUT/'catalog_end.json',php(BRIDGE,('catalog',),{}))
    manifest=read(OUT/'manifest.json')
    unchanged=all(sha(SITE/p)==h for p,h in manifest['source_sha256'].items())
    save(OUT/'completion.json',{'finished_utc':datetime.now(timezone.utc).isoformat(),'source_unchanged':unchanged,
        'catalog_equal':read(OUT/'catalog_start.json')==read(OUT/'catalog_end.json'),'outcome_files':len(list((OUT/'outcomes').glob('*.json')))})
    print('COMPLETE',flush=True)
if __name__=='__main__':
    {'prepare':prepare,'test':test,'run':run}[sys.argv[1]]()
