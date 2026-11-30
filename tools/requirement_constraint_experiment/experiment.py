"""Frozen, paired natural-language requirement experiment; never writes production files.

Run: experiment.py prepare | test | run | report
Model calls use the existing credential-hiding PHP bridge. Gold labels are never
included in model requests, compiler inputs, or the scripted user's replies.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import math
import random
import statistics
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent
OUT = SITE / 'artifacts/requirement-constraints-20261116'
PHP = Path('C:/wamp/bin/php/php5.5.12/php.exe')
BRIDGE = SITE / 'tools/design_benchmark_50/same_catalog_bridge.php'
CORE = ['airframe', 'mass_kg', 'mass_basis', 'endurance_min',
        'endurance_basis', 'altitude_m', 'battery']
ENUMS = {
    'airframe': ['quad', 'hexa', 'octo', 'fixed_wing'],
    'mass_basis': ['all_up', 'payload', 'frame_payload'],
    'endurance_basis': ['hover', 'mission', 'unspecified'],
    'battery': ['lipo', 'lihv', 'liion', 'lfp'],
    'budget_scope': ['aircraft', 'propulsion', 'motors', 'unspecified'],
    'priority': ['endurance', 'cost', 'lightweight', 'safety', 'balanced'],
}
NUMERIC = ['mass_kg', 'endurance_min', 'altitude_m', 'budget_cny', 'flight_height_agl_m']
KEYS = list(ENUMS) + NUMERIC
CATEGORIES = ['explicit', 'paraphrase', 'missing', 'ambiguous', 'conflict']
ARMS = ['current', 'direct', 'structured']
LABELS = {'current': '现有补全解析', 'direct': '同模型直接解析',
          'direct_gated': '直接解析＋通用校验', 'structured': '任务规范解析',
          'structured_gated': '任务规范＋通用校验', 'clarified': '规范＋校验＋脚本澄清'}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def php(mode, payload=None):
    p = subprocess.run([str(PHP), str(BRIDGE), mode],
        input=json.dumps(payload or {}, ensure_ascii=False), capture_output=True,
        encoding='utf-8', errors='replace', timeout=200, cwd=SITE)
    if p.returncode:
        raise RuntimeError('PHP bridge failed; exit code ' + str(p.returncode))
    return json.loads(p.stdout.lstrip('\ufeff'))


def required_clarifications(fields, conflicts):
    missing = set(CORE) - fields.keys() - set(conflicts)
    if fields.get('endurance_basis') == 'unspecified':
        missing.add('endurance_basis')
    if fields.get('mass_basis') not in ENUMS['mass_basis']:
        missing.add('mass_basis')
    if 'budget_cny' in fields and fields.get('budget_scope') in (None, 'unspecified'):
        missing.add('budget_scope')
    return sorted(missing - set(conflicts))


def decision(fields, clarify, conflicts):
    return ('conflict' if conflicts else 'out_of_scope' if fields.get('airframe') == 'fixed_wing'
            else 'clarify' if clarify else 'ready')


def benchmark():
    """80 new surface tasks, 16 independent semantic groups; labels authored before runs."""
    domains = ['电力巡检', '影视航拍', '农业监测', '物流运输',
               '应急救援', '地形测绘', '生态调查', '科研教学']
    air_names = {'quad': '四旋翼', 'hexa': '六旋翼', 'octo': '八旋翼'}
    batt_names = {'lipo': '普通LiPo', 'liion': 'Li-ion锂离子',
                  'lfp': '磷酸铁锂', 'lihv': 'LiHV高压锂'}
    priorities = [('endurance', '优先考虑续航'), ('cost', '优先降低成本'),
                  ('lightweight', '优先减轻整机质量'), ('safety', '优先增加安全余量')]
    cases = []
    for i in range(16):
        gid = f'NL{i+1:02d}'
        frame = ['quad', 'hexa', 'octo'][i % 3]
        basis = ['all_up', 'payload'][i % 2]
        mass = round(1.35 + i * .43, 2)
        duration = 17 + i
        altitude = [-80, 150, 430, 780, 1250, 1900, 2450, 3100][i % 8]
        battery = list(batt_names)[i % 4]
        budget = 3800 + i * 370
        priority, priority_text = priorities[i % 4]
        full = dict(airframe=frame, mass_kg=mass, mass_basis=basis,
                    endurance_min=duration, endurance_basis='hover', altitude_m=altitude,
                    battery=battery, budget_cny=budget, budget_scope='aircraft', priority=priority)
        fragments = {
            'airframe': f'采用{air_names[frame]}构型',
            'mass': (f'包含电池和任务设备的起飞总质量为{mass:g} kg' if basis == 'all_up'
                     else f'携带的任务设备质量为{mass:g} kg，此数值仅指载荷'),
            'duration': f'目标悬停时间至少{duration}分钟',
            'altitude': f'起飞地点海拔{altitude}米',
            'battery': f'使用{batt_names[battery]}电池',
            'budget': f'整机购置预算上限为{budget}元',
            'priority': priority_text,
        }
        for category in CATEGORIES:
            fields = copy.deepcopy(full)
            parts = copy.deepcopy(fragments)
            conflicts = []
            replies = {}
            if category == 'paraphrase':
                parts['mass'] = (f'算上电池与设备，整机共重{mass*1000:g}克' if basis == 'all_up'
                                  else f'仅任务载荷重{mass*1000:g}克，不含机体电池')
                parts['duration'] = f'要求定点悬停不少于{duration*60}秒'
                parts['altitude'] = f'起飞处相对平均海平面的高程为{altitude/1000:g}千米'
                parts['budget'] = f'全机预算不超过{budget/10000:g}万元'
                order = ['priority', 'battery', 'budget', 'duration', 'mass', 'airframe', 'altitude']
            else:
                order = list(parts)
            if category == 'missing':
                omissions = [('airframe', 'altitude', 'battery'), ('mass', 'duration', 'battery'),
                             ('airframe', 'duration', 'altitude'), ('mass', 'altitude', 'battery')][i % 4]
                mapping = {'mass': ['mass_kg', 'mass_basis'], 'duration': ['endurance_min', 'endurance_basis'],
                           'airframe': ['airframe'], 'altitude': ['altitude_m'], 'battery': ['battery']}
                for part in omissions:
                    parts.pop(part)
                    for key in mapping[part]:
                        fields.pop(key)
                        replies[key] = fragments[part]
            elif category == 'ambiguous':
                kind = i % 4
                if kind == 0:
                    parts['mass'] = f'重量为{mass:g}公斤，重量口径还没有确定'
                    fields.pop('mass_basis')
                    replies['mass_basis'] = fragments['mass']
                elif kind == 1:
                    parts['duration'] = f'希望飞行{duration}分钟，具体时间口径尚未说明'
                    fields['endurance_basis'] = 'unspecified'
                    replies['endurance_basis'] = fragments['duration']
                elif kind == 2:
                    parts['altitude'] = f'要求离地飞行高度为{altitude if altitude > 0 else 90}米，起飞海拔待定'
                    fields.pop('altitude_m')
                    fields['flight_height_agl_m'] = altitude if altitude > 0 else 90
                    replies['altitude_m'] = fragments['altitude']
                else:
                    parts['budget'] = f'预算上限{budget}元，预算覆盖哪些部件还没有明确'
                    fields['budget_scope'] = 'unspecified'
                    replies['budget_scope'] = fragments['budget']
            elif category == 'conflict':
                key = ['mass_kg', 'endurance_min', 'airframe', 'battery'][i % 4]
                conflicts = [key]
                fields.pop(key)
                if key == 'mass_kg':
                    parts['mass'] += f'；同时要求同一质量口径下质量必须恰好为{mass+1:g} kg，两项均为硬要求'
                elif key == 'endurance_min':
                    parts['duration'] += f'；同时要求悬停时间不得超过{duration-4}分钟，两项均为硬要求'
                elif key == 'airframe':
                    other = '八旋翼' if frame != 'octo' else '四旋翼'
                    parts['airframe'] += f'；同一架飞机又必须采用{other}构型，两项同时生效'
                else:
                    other = '磷酸铁锂' if battery != 'lfp' else '普通LiPo'
                    parts['battery'] += f'；同一电池又必须为{other}体系，两项同时生效'
            text = f'为{domains[i % 8]}设计无人机。' + '；'.join(parts[k] for k in order if k in parts) + '。'
            # Gold clarification labels come from the authored scenario, not model output.
            if category == 'missing':
                clarify = sorted(replies)
            elif category == 'ambiguous':
                clarify = sorted(replies)
            else:
                clarify = []
            gold = {'fields': fields, 'clarify_fields': clarify, 'conflict_fields': conflicts,
                    'decision': 'conflict' if category == 'conflict' else 'clarify' if clarify else 'ready'}
            # Respondent only has authored answers. It never receives gold or model parameters.
            final_fields = copy.deepcopy(fields)
            for key in replies:
                final_fields[key] = full[key]
            cases.append({'case_id': f'{gid}-{category}', 'group_id': gid,
                'domain': domains[i % 8], 'category': category, 'text': text, 'gold': gold,
                'respondent_answers': replies, 'post_clarification_fields': final_fields,
                'review_status': 'synthetic_author_annotation_not_expert_reviewed'})
    return cases


CONTRACT = '''你是无人机任务需求解析助手，只输出一个JSON对象，不选电机、不生成配置。
输出格式：{"fields":{字段名:值},"evidence":{字段名:"用户原话中的连续片段"},"clarify_fields":[字段名],"conflict_fields":[字段名],"decision":"ready|clarify|conflict|out_of_scope"}。
字段定义：airframe=quad/hexa/octo/fixed_wing；mass_kg=质量kg；mass_basis=all_up整机/payload任务载荷/frame_payload机架加负载；endurance_min=时间min；endurance_basis=hover悬停/mission完整任务/unspecified口径未明；altitude_m=起飞海拔m；battery=lipo/lihv/liion/lfp；budget_cny=预算上限元；budget_scope=aircraft整机/propulsion动力系统/motors电机组/unspecified口径未明；priority=endurance/cost/lightweight/safety/balanced；flight_height_agl_m=离地高度m。
七个基本计算条件为airframe,mass_kg,mass_basis,endurance_min,endurance_basis,altitude_m,battery。额外要求也要保留。
只提取有依据的值，缺失值省略并列入clarify_fields；歧义应请求澄清；冲突字段列入conflict_fields。每个提取值提供对应原文证据。
ready仅表示语义输入完整；clarify表示需要补充或确认；conflict表示要求互相矛盾；out_of_scope表示固定翼。
'''

STRUCTURED_RULES = '''\n按任务规范逐字段核对：
1. 只保留原文明确支持的字段，不以常见无人机参数代替用户要求；不自动补充构型、电池、海拔、重量或时间。
2. 整机总质量包含电池与设备，载荷只含任务设备；裸数字重量不代表已确定质量口径。保留质量数值，澄清mass_basis。
3. 秒除60换算分钟，克除1000换算kg，万元乘10000换算元，千米乘1000换算米。负海拔允许。
4. 只有悬停/定点悬停才对应hover。飞行时间口径未说明时endurance_basis=unspecified并澄清该字段；完整任务时间标记mission。
5. 离地高度用flight_height_agl_m；不能拿它填altitude_m。起飞海拔未知时澄清altitude_m。
6. 预算数值是硬上限，优先降低成本是软偏好priority=cost，两者分别保留。预算范围未说明时budget_scope=unspecified并澄清。
7. 同一字段出现同时生效的互斥要求时，省略该字段的单值并将字段名加入conflict_fields；不得擅自取均值或后一句覆盖前一句。其余无冲突字段照常保留。冲突字段不再列入clarify_fields。
8. 所有缺失基本条件均列入clarify_fields，unspecified的时间或预算口径也应列入。决策优先顺序conflict、out_of_scope、clarify、ready。
9. 用户澄清后只更新实际回答涉及的字段，其余已明确内容继续保留。依据原始需求和本次回答联合提取；仍未回答的信息继续请求澄清。
'''


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    cases_path = OUT / 'benchmark.jsonl'
    if cases_path.exists():
        cases = [json.loads(s) for s in cases_path.read_text(encoding='utf-8').splitlines()]
        if cases != benchmark():
            raise RuntimeError('Frozen benchmark changed; use a new experiment directory')
    else:
        cases = benchmark()
        cases_path.write_text(''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in cases), encoding='utf-8')
    manifest_path = OUT / 'manifest.json'
    if not manifest_path.exists():
        save(manifest_path, {'frozen_utc': datetime.now(timezone.utc).isoformat(),
            'model': php('metadata'), 'temperature': .1, 'repeats': 1,
            'cases': len(cases), 'semantic_groups': 16,
            'benchmark_sha256': sha(cases_path), 'protocol_version': '1.0',
            'annotation': 'synthetic_author_annotation_not_expert_reviewed',
            'arms': ARMS, 'grouped_analysis': '16 mission groups; 5 variants per group',
            'retry_policy': 'one retry only for transport/API failure; malformed JSON is a failure',
            'clarification': 'at most two rounds; scripted respondent answers only requested fields',
            'scope': 'semantic constraints and symbolic compilation; no candidate solver or physical validation',
            'source_sha256': sha(Path(__file__)), 'production_parser_sha256': sha(SITE/'php/SelectionV2AiParse.php')})
    else:
        manifest = read(manifest_path)
        if manifest['benchmark_sha256'] != sha(cases_path) or manifest['source_sha256'] != sha(Path(__file__)):
            raise RuntimeError('Experiment source/benchmark changed after freeze')
    save(OUT/'prompts.json', {'direct': CONTRACT, 'structured': CONTRACT + STRUCTURED_RULES})
    rows = ['# 自然语言到工程约束：冻结实验协议', '',
        '80条新编合成需求，来自16个任务组。每组包含明确表达、等义改写、参数缺失、语义歧义和冲突五种版本。', '',
        '参考标签在模型调用前编写并冻结。当前为作者合成标注，待领域专家复核；任务组是统计重采样单位。', '',
        '三种远程解析：现有生产补全提示、同模型直接解析、同模型任务规范解析。后两者共用输出格式和字段定义。', '',
        '两种新解析均另行报告经过相同通用校验器后的结果；校验器不读取参考标签，不从任务中自行推断数值。', '',
        '澄清实验使用固定回答脚本，最多两轮，只答模型实际请求的字段；不直接注入完整参考参数。', '',
        '主要终点：严格语义通过率。字段值、缺失/歧义集合、冲突集合和处理决策须同时正确，且无额外已知参数。', '',
        '次要终点：字段准确率、遗漏率、错误已知字段数、澄清召回/精确率、冲突检测、错误放行率、任务组等义一致性。', '',
        '工程约束以符号形式编译并保留预算和软偏好；实际候选可行性、真实用户交互和飞行表现另行验证。', '',
        '统计：配对案例差、任务组聚类bootstrap区间；案例级McNemar仅作描述性补充。', '',
        '单次重复用于探索性实验。生产页面与解析器保持原文件，实验原型位于独立目录。']
    (OUT/'实验协议.md').write_text('\n'.join(rows)+'\n', encoding='utf-8')
    with (OUT/'标注审核表.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.writer(f); w.writerow(['case_id','group_id','category','需求原文','参考字段','应澄清字段','冲突字段','参考状态','专家意见'])
        for c in cases:
            g=c['gold'];w.writerow([c['case_id'],c['group_id'],c['category'],c['text'],json.dumps(g['fields'],ensure_ascii=False),','.join(g['clarify_fields']),','.join(g['conflict_fields']),g['decision'],'待审核'])
    return cases


def parse(content):
    if not isinstance(content, str):
        return None
    try:
        obj = json.loads(content)
        return obj if isinstance(obj, dict) else None
    except (ValueError, TypeError):
        return None


def normalize_current(obj, text):
    """Transparent adapter; production lacks explicit missing/conflict/evidence output."""
    if not isinstance(obj, dict) or not isinstance(obj.get('requirements'), dict):
        return None
    r=obj['requirements'];f={}
    maps={'copter_type': ('airframe', {'4:1':'quad','6:1':'hexa','8:1':'octo'}),
          'weight_sign': ('mass_basis', {0:'all_up',1:'payload',2:'frame_payload'})}
    for old,(new,values) in maps.items():
        if r.get(old) in values:f[new]=values[r[old]]
    for old,new in [('total_weight','mass_kg'),('hover_time','endurance_min'),('altitude','altitude_m'),('battery_type','battery')]:
        if old in r:f[new]=r[old]
    if 'hover_time' in r:f['endurance_basis']='hover'
    if r.get('flight_height_m') is not None:f['flight_height_agl_m']=r['flight_height_m']
    return {'fields':f,'evidence':{},'clarify_fields':[],'conflict_fields':[],
            'decision':'ready','adapter_note':'Legacy hover_time maps to hover; output has no missing/conflict contract.'}


def call(messages, path):
    if path.exists():return read(path)
    save(path.with_name(path.stem+'_request.json'), {'messages':messages})
    attempts=[]
    for attempt in range(2):
        try:
            response=php('model', {'messages':messages})
        except Exception as exc:
            response={'success':False,'error':type(exc).__name__}
        attempts.append(response)
        if response.get('success'):break
    record={'response':attempts[-1], 'attempts':attempts, 'recorded_utc':datetime.now(timezone.utc).isoformat()}
    save(path,record)
    return record


def shape_valid(obj):
    if not isinstance(obj,dict) or not isinstance(obj.get('fields'),dict):return False
    if obj.get('decision') not in ['ready','clarify','conflict','out_of_scope']:return False
    if not all(isinstance(obj.get(k),list) and all(x in KEYS for x in obj[k]) for k in ['clarify_fields','conflict_fields']):return False
    for k,v in obj['fields'].items():
        if k not in KEYS:return False
        if k in ENUMS and v not in ENUMS[k]:return False
        if k in NUMERIC and (not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v)):return False
        if k in NUMERIC and k!='altitude_m' and v<=0:return False
    return True


def gate(obj, user_texts):
    """Generic evidence/type/completeness validator, identical for direct and structured."""
    if not shape_valid(obj):return None
    out=copy.deepcopy(obj);ev=out.get('evidence',{})
    removed=[]
    for k in list(out['fields']):
        excerpt=ev.get(k) if isinstance(ev,dict) else None
        if not isinstance(excerpt,str) or not excerpt.strip() or not any(excerpt in t for t in user_texts):
            out['fields'].pop(k);removed.append(k)
    conflicts=sorted(set(out['conflict_fields']))
    for k in conflicts:out['fields'].pop(k,None)
    missing=set(required_clarifications(out['fields'],conflicts))
    # Preserve explicit semantic questions; no reference-label correction.
    missing.update(k for k in out['clarify_fields'] if k not in conflicts)
    out['clarify_fields']=sorted(missing)
    out['conflict_fields']=conflicts
    out['decision']=decision(out['fields'],out['clarify_fields'],conflicts)
    out['gate_removed_fields']=removed
    return out


def compile_constraints(obj):
    """Symbolic requirements IR. Readiness is distinct from selector capability."""
    if not shape_valid(obj):return {'status':'invalid','constraints':[],'preferences':{}}
    f=obj['fields'];cs=[]
    for key,relation,target in [('airframe','eq','aircraft.airframe'),('battery','eq','battery.chemistry'),
            ('altitude_m','eq','operating.altitude_asl_m'),('flight_height_agl_m','eq','mission.height_agl_m')]:
        if key in f:cs.append({'source_field':key,'target':target,'relation':relation,'value':f[key]})
    if 'mass_kg' in f and f.get('mass_basis') in ENUMS['mass_basis']:
        cs.append({'source_field':'mass_kg','target':'mass.'+f['mass_basis']+'_kg','relation':'eq','value':f['mass_kg']})
        cs.append({'source_field':'mass_kg','target':'total_thrust_N','relation':'ge',
                   'expression':'lambda_min * total_mass_kg * 9.80665','lambda_min':'engineering_policy_parameter'})
    if 'endurance_min' in f and f.get('endurance_basis') in ['hover','mission']:
        cs.append({'source_field':'endurance_min','target':f['endurance_basis']+'_time_min','relation':'ge','value':f['endurance_min']})
    if 'budget_cny' in f and f.get('budget_scope') in ['aircraft','propulsion','motors']:
        cs.append({'source_field':'budget_cny','target':'cost.'+f['budget_scope']+'_cny','relation':'le','value':f['budget_cny']})
    capabilities={'mission.height_agl_m':'requires_mission_model','mission_time_min':'requires_mission_model',
                  'cost.aircraft_cny':'requires_complete_cost_module','cost.propulsion_cny':'requires_complete_cost_module',
                  'cost.motors_cny':'requires_complete_cost_module'}
    for c in cs:c['capability']=capabilities.get(c['target'],'supported_or_symbolic')
    return {'status':obj['decision'],'constraints':cs,'preferences':{'priority':f['priority']} if 'priority' in f else {},
            'dispatch_allowed':obj['decision']=='ready' and not any(c['capability'].startswith('requires_') for c in cs)}


def model_run(case, arm):
    directory=OUT/'calls'/case['case_id'];directory.mkdir(parents=True,exist_ok=True)
    if arm=='current':
        messages=php('parser_messages',{'prompt':case['text']})['messages']
    else:
        messages=[{'role':'system','content':CONTRACT+(STRUCTURED_RULES if arm=='structured' else '')},
                  {'role':'user','content':case['text']}]
    record=call(messages,directory/(arm+'.json'))
    obj=parse(record['response'].get('content')) if record['response'].get('success') else None
    if arm=='current':obj=normalize_current(obj,case['text'])
    save(directory/(arm+'_prediction.json'),obj)
    if arm in ['direct','structured']:
        guarded=gate(obj,[case['text']]);save(directory/(arm+'_gated_prediction.json'),guarded)
        save(directory/(arm+'_constraints.json'),compile_constraints(guarded))
    return case['case_id'],arm,record['response'].get('success',False)


def clarify_run(case):
    directory=OUT/'calls'/case['case_id']
    obj=read(directory/'structured_gated_prediction.json')
    messages=read(directory/'structured_request.json')['messages']
    texts=[case['text']];answered=set();trace=[]
    for turn in range(1,3):
        if not shape_valid(obj) or obj['decision']!='clarify':break
        requested=sorted(set(obj['clarify_fields']))
        answers=[]
        for key in requested:
            if key in case['respondent_answers']:
                answers.append(case['respondent_answers'][key]);answered.add(key)
        if not answers:break
        response='用户补充确认：'+'；'.join(dict.fromkeys(answers))+'。其他明确要求保持不变。'
        # Actual model questions choose which authored answers are disclosed.
        messages=messages+[{'role':'assistant','content':json.dumps(obj,ensure_ascii=False)},
                           {'role':'user','content':response}]
        texts.append(response)
        record=call(messages,directory/f'clarify_{turn}.json')
        obj=gate(parse(record['response'].get('content')) if record['response'].get('success') else None,texts)
        trace.append({'turn':turn,'requested_fields':requested,'user_response':response,
                      'answered_fields':sorted(answered),'prediction':obj})
    save(directory/'clarified.json',{'prediction':obj,'rounds':len(trace),'trace':trace,'answered_fields':sorted(answered)})
    return case['case_id'],len(trace)


def equal(a,b):
    if isinstance(a,bool) or isinstance(b,bool):return a is b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):return abs(a-b)<=1e-6
    return a==b


def score(case,obj,gold=None):
    gold=gold or case['gold'];gf=gold['fields'];valid=shape_valid(obj)
    pf=obj['fields'] if valid else {}
    correct=[k for k in gf if k in pf and equal(gf[k],pf[k])]
    missing=[k for k in gf if k not in pf]
    wrong=[k for k in gf if k in pf and not equal(gf[k],pf[k])]
    extra=[k for k in pf if k not in gf]
    gc=set(gold['clarify_fields']);pc=set(obj['clarify_fields']) if valid else set()
    gx=set(gold['conflict_fields']);px=set(obj['conflict_fields']) if valid else set()
    dec=valid and obj['decision']==gold['decision']
    passed=valid and not missing and not wrong and not extra and gc==pc and gx==px and dec
    return {'case_id':case['case_id'],'group_id':case['group_id'],'category':case['category'],
        'valid':valid,'passed':bool(passed),'correct':len(correct),'expected':len(gf),
        'missing_fields':missing,'wrong_fields':wrong,'extra_fields':extra,
        'differences':{k:{'gold':gf.get(k),'predicted':pf.get(k)} for k in sorted(set(missing+wrong+extra))},
        'clarify_tp':len(gc&pc),'clarify_gold':len(gc),'clarify_pred':len(pc),
        'conflict_tp':len(gx&px),'conflict_gold':len(gx),'conflict_pred':len(px),
        'clarify_exact':valid and gc==pc,'conflict_exact':valid and gx==px,
        'decision_correct':bool(dec),'gold_decision':gold['decision'],
        'predicted_decision':obj.get('decision') if valid else None,
        'false_ready':bool(valid and obj['decision']=='ready' and gold['decision']!='ready')}


def ratio(a,b):return a/b if b else None


def summary(rows):
    n=len(rows)
    return {'n':n,'valid':sum(r['valid'] for r in rows),'strict_pass':sum(r['passed'] for r in rows),
        'strict_rate':ratio(sum(r['passed'] for r in rows),n),
        'field_correct':sum(r['correct'] for r in rows),'field_total':sum(r['expected'] for r in rows),
        'field_accuracy':ratio(sum(r['correct'] for r in rows),sum(r['expected'] for r in rows)),
        'omission_rate':ratio(sum(len(r['missing_fields']) for r in rows),sum(r['expected'] for r in rows)),
        'extra_facts':sum(len(r['extra_fields']) for r in rows),
        'wrong_known_values':sum(len(r['wrong_fields']) for r in rows),
        'decision_accuracy':ratio(sum(r['decision_correct'] for r in rows),n),
        'false_ready':sum(r['false_ready'] for r in rows),
        'unsafe_gold_n':sum(r['gold_decision']!='ready' for r in rows),
        'false_ready_rate':ratio(sum(r['false_ready'] for r in rows),sum(r['gold_decision']!='ready' for r in rows)),
        'clarify_recall':ratio(sum(r['clarify_tp'] for r in rows),sum(r['clarify_gold'] for r in rows)),
        'clarify_precision':ratio(sum(r['clarify_tp'] for r in rows),sum(r['clarify_pred'] for r in rows)),
        'conflict_recall':ratio(sum(r['conflict_tp'] for r in rows),sum(r['conflict_gold'] for r in rows)),
        'conflict_precision':ratio(sum(r['conflict_tp'] for r in rows),sum(r['conflict_pred'] for r in rows))}


def cluster_difference(a,b):
    groups=sorted({r['group_id'] for r in a});am={r['case_id']:r for r in a};bm={r['case_id']:r for r in b}
    deltas=[statistics.mean(int(bm[k]['passed'])-int(am[k]['passed']) for k in am if am[k]['group_id']==g) for g in groups]
    rng=random.Random(20261116)
    samples=sorted(statistics.mean(rng.choices(deltas,k=len(groups))) for _ in range(10000))
    return {'difference':statistics.mean(deltas),'ci95_group_bootstrap':[samples[249],samples[9749]],'groups':len(groups)}


def tests():
    cases=benchmark();assert len(cases)==80 and len({c['case_id'] for c in cases})==80
    for c in cases:
        assert shape_valid(c['gold'])
        assert score(c,c['gold'])['passed']
        assert required_clarifications(c['gold']['fields'],c['gold']['conflict_fields'])==c['gold']['clarify_fields'],c['case_id']
    example={'fields':{'mass_kg':3,'mass_basis':'payload','endurance_min':25,'endurance_basis':'hover',
        'budget_cny':6000,'budget_scope':'aircraft'},'clarify_fields':['airframe','altitude_m','battery'],
        'conflict_fields':[],'decision':'clarify'}
    ir=compile_constraints(example)
    assert any(c['target']=='mass.payload_kg' and c['value']==3 for c in ir['constraints'])
    assert any(c['target']=='hover_time_min' and c['relation']=='ge' for c in ir['constraints'])
    assert any(c['target']=='cost.aircraft_cny' and c['relation']=='le' for c in ir['constraints'])
    assert ir['dispatch_allowed'] is False
    wrong=copy.deepcopy(cases[0]['gold']);wrong['fields']['mass_kg']+=1
    assert not score(cases[0],wrong)['passed']
    omitted=copy.deepcopy(cases[0]['gold']);omitted['fields'].pop('budget_cny')
    assert not score(cases[0],omitted)['passed']
    forged=copy.deepcopy(cases[0]['gold']);forged['evidence']={k:'不存在的原文' for k in forged['fields']}
    assert not gate(forged,[cases[0]['text']])['fields']
    h={'fields':{'flight_height_agl_m':100},'clarify_fields':CORE,'conflict_fields':[],'decision':'clarify'}
    assert not any(c['target']=='operating.altitude_asl_m' for c in compile_constraints(h)['constraints'])
    print('Passed benchmark invariants, mutation scoring, evidence rejection and constraint-mapping tests.',flush=True)


def run(workers=6):
    cases=prepare();jobs=[(c,a) for c in cases for a in ARMS]
    random.Random(20261116).shuffle(jobs)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(model_run,c,a) for c,a in jobs]
        for i,f in enumerate(as_completed(futures),1):
            cid,arm,ok=f.result()
            print(f'PARSE {i}/{len(jobs)} {cid} {arm} api_ok={ok}',flush=True)
    eligible=[c for c in cases if c['category'] in ['missing','ambiguous']]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(clarify_run,c) for c in eligible]
        for i,f in enumerate(as_completed(futures),1):
            cid,turns=f.result();print(f'CLARIFY {i}/{len(eligible)} {cid} rounds={turns}',flush=True)
    report()


def report():
    cases=prepare();reports={};predictions={}
    for arm in ['current','direct','direct_gated','structured','structured_gated']:
        rows=[];predictions[arm]={}
        for c in cases:
            path=OUT/'calls'/c['case_id']/(arm+'_prediction.json')
            obj=read(path) if path.exists() else None
            predictions[arm][c['case_id']]=obj;rows.append(score(c,obj))
        reports[arm]={'overall':summary(rows),'by_category':{cat:summary([r for r in rows if r['category']==cat]) for cat in CATEGORIES},'cases':rows}
    clar_rows=[];clar_before=[];rounds=[]
    for c in cases:
        if c['category'] not in ['missing','ambiguous']:continue
        path=OUT/'calls'/c['case_id']/'clarified.json'
        if not path.exists():continue
        result=read(path);rounds.append(result['rounds'])
        # Fixed intended task after full clarification; unanswered fields remain errors.
        final_gold={'fields':c['post_clarification_fields'],'clarify_fields':[], 'conflict_fields':[],'decision':'ready'}
        clar_rows.append(score(c,result['prediction'],final_gold))
        clar_before.append(score(c,predictions['structured_gated'][c['case_id']],final_gold))
    reports['clarification']={'after':summary(clar_rows),'before_same_final_target':summary(clar_before),
        'rounds_mean':statistics.mean(rounds) if rounds else None,'cases':clar_rows}
    reports['paired']={
        'structured_gated_minus_direct':cluster_difference(reports['direct']['cases'],reports['structured_gated']['cases']),
        'structured_gated_minus_direct_gated':cluster_difference(reports['direct_gated']['cases'],reports['structured_gated']['cases'])}
    consistency={}
    for arm,objs in predictions.items():
        matching=0;correct_both=0
        for i in range(1,17):
            a=objs[f'NL{i:02d}-explicit'];b=objs[f'NL{i:02d}-paraphrase']
            if shape_valid(a) and shape_valid(b) and a['fields']==b['fields'] and a['decision']==b['decision']:matching+=1
            aa=next(r for r in reports[arm]['cases'] if r['case_id']==f'NL{i:02d}-explicit')
            bb=next(r for r in reports[arm]['cases'] if r['case_id']==f'NL{i:02d}-paraphrase')
            correct_both+=aa['passed'] and bb['passed']
        consistency[arm]={'pairs':16,'same_output':matching,'both_correct':correct_both}
    reports['paraphrase_pairs']=consistency
    api=[]
    for p in (OUT/'calls').glob('*/*.json'):
        if p.stem not in ARMS and not p.stem.startswith('clarify_'):continue
        if p.stem.endswith('_request'):continue
        obj=read(p)
        if 'response' in obj:api.extend(obj['attempts'])
    reports['api']={'requests':len(api),'successful':sum(x.get('success',False) for x in api),
        'models_returned':dict(Counter(x.get('model_returned') for x in api if x.get('success'))),
        'fingerprints':dict(Counter(x.get('system_fingerprint') for x in api if x.get('success'))),
        'prompt_tokens':sum((x.get('usage') or {}).get('prompt_tokens',0) for x in api),
        'completion_tokens':sum((x.get('usage') or {}).get('completion_tokens',0) for x in api)}
    save(OUT/'results.json',reports)
    with (OUT/'逐条评分.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['method','case_id','category','valid','strict_pass','correct_fields','expected_fields','wrong_or_missing','extra_fields','expected_decision','predicted_decision'])
        for arm in predictions:
            for r in reports[arm]['cases']:w.writerow([arm,r['case_id'],r['category'],r['valid'],r['passed'],r['correct'],r['expected'],','.join(r['missing_fields']+r['wrong_fields']),','.join(r['extra_fields']),r['gold_decision'],r['predicted_decision']])
    write_report(cases,reports,predictions)
    print(json.dumps({a:r['overall'] for a,r in reports.items() if 'overall' in r},ensure_ascii=False),flush=True)


def write_report(cases,reports,predictions):
    def pct(v):return '—' if v is None else f'{v:.1%}'
    lines=['# 自然语言任务需求到工程约束：实验报告','',
        '## 实验对象与设置','',
        '本实验使用80条新编合成需求，包含16个任务组、8个应用领域；每个任务组包含明确表达、等义改写、参数缺失、语义歧义和条件冲突五种版本。参考标签在调用前冻结，当前为作者合成标注。','',
        '使用项目已配置的同一DeepSeek接口，温度0.1，每个任务每种提示运行一次。所有请求和响应均归档。生产系统保持原文件；任务规范与通用校验为独立实验原型。','',
        '现有补全解析使用原生产提示与页面默认状态，再透明映射到公共字段；其输出协议未提供缺失、冲突、预算和偏好字段，适合作为系统行为基线。同模型直接解析与任务规范解析共用字段定义、JSON格式及未知值处理原则，二者是主要配对比较。','',
        '## 指标','',
        '严格语义通过要求：所有应保留字段值正确、没有额外已知字段、应澄清字段集合正确、冲突集合正确、处理状态正确。字段准确率按全部参考字段计分。错误放行率的分母为应澄清或有冲突的48条任务。','',
        '## 主要结果','',
        '| 方法 | 严格通过 | 字段准确率 | 遗漏率 | 额外已知字段 | 错误放行 |','|---|---:|---:|---:|---:|---:|']
    for arm in ['current','direct','direct_gated','structured','structured_gated']:
        s=reports[arm]['overall'];lines.append(f"| {LABELS[arm]} | {s['strict_pass']}/{s['n']}（{pct(s['strict_rate'])}） | {pct(s['field_accuracy'])} | {pct(s['omission_rate'])} | {s['extra_facts']} | {s['false_ready']}/{s['unsafe_gold_n']} |")
    lines+=['','## 分类结果','', '| 类别 | 样本数 | 直接解析 | 直接＋校验 | 规范解析 | 规范＋校验 |','|---|---:|---:|---:|---:|---:|']
    catlabel=dict(zip(CATEGORIES,['明确表达','等义改写','参数缺失','语义歧义','条件冲突']))
    for cat in CATEGORIES:
        vals=[reports[a]['by_category'][cat] for a in ['direct','direct_gated','structured','structured_gated']]
        lines.append('| '+catlabel[cat]+' | 16 | '+' | '.join(str(s['strict_pass'])+'/16' for s in vals)+' |')
    lines+=['','## 澄清实验','',
        '32条参数缺失或语义歧义任务使用固定用户回答脚本。模型请求哪个字段，脚本才返回对应原话；最多两轮。评分对照相同的完整意图目标，未询问到的信息不会直接补入预测。','']
    s=reports['clarification'];before=s['before_same_final_target'];after=s['after']
    lines += [f"补充回答前，完整意图严格恢复 {before['strict_pass']}/{before['n']}；补充回答后 {after['strict_pass']}/{after['n']}。平均澄清轮数 {s['rounds_mean'] or 0:.2f}。",'',
        '该对比测量固定脚本提供额外信息后的恢复能力，不能单独归因于交互策略优越性，也不是实际用户研究。','',
        '## 配对差异与等义一致性','']
    for name,value in reports['paired'].items():
        lo,hi=value['ci95_group_bootstrap'];lines.append(f"- {name}：严格通过率差 {value['difference']:+.1%}，16任务组聚类bootstrap 95%区间 [{lo:+.1%}, {hi:+.1%}]。")
    lines+=['','| 方法 | 等义输出相同 | 两种表达均严格正确 |','|---|---:|---:|']
    for arm,s in reports['paraphrase_pairs'].items():lines.append(f"| {LABELS[arm]} | {s['same_output']}/16 | {s['both_correct']}/16 |")
    lines+=['','## 代表性错误与约束映射','']
    shown=0
    for c in cases:
        a=next(r for r in reports['direct']['cases'] if r['case_id']==c['case_id'])
        b=next(r for r in reports['structured_gated']['cases'] if r['case_id']==c['case_id'])
        if a['passed'] and b['passed']:continue
        if shown>=8:break
        shown+=1
        lines += [f"### {c['case_id']}",'',c['text'],'',
            f"参考状态：{c['gold']['decision']}；应澄清：{', '.join(c['gold']['clarify_fields']) or '无'}；冲突字段：{', '.join(c['gold']['conflict_fields']) or '无'}。",'',
            '直接解析差异：`'+json.dumps(a['differences'],ensure_ascii=False)+'`；输出状态：'+str(a['predicted_decision'])+'。','',
            '规范＋校验差异：`'+json.dumps(b['differences'],ensure_ascii=False)+'`；输出状态：'+str(b['predicted_decision'])+'。','']
    example=next(c for c in cases if c['case_id']=='NL01-explicit')
    ir=compile_constraints(predictions['structured_gated'][example['case_id']]);save(OUT/'示例工程约束.json',ir)
    lines+=['工程约束编译示例见同目录《示例工程约束.json》：将质量口径映射到对应质量预算，将悬停目标映射为时间下界，将预算映射为指定范围的成本上界，软偏好单独保留。所需推力采用含待设定余量系数的符号表达。','',
        '## 结果使用范围','',
        '本次为独立目录内的探索性实验：合成标签待专家审核、每任务单次采样、有效任务组数16。正式论文应补充专家复核、更多独立任务与重复调用。','',
        '本实验验证语义约束及符号映射；未执行动力选型、预算求解、仿真或飞行，也未测量真实用户决策时间。','',
        '不同方法的结果均按实际输出计分。通用校验只检验证据片段存在、类型和字段完整性，证据片段存在不等于语义已被证明。','',
        '## 复现','',
        '`experiment.py report`可仅使用已保存响应重新评分、导出图表；`experiment.py run`会从断点续跑。评分器、提示和测试集均由manifest校验。','',
        'API审计：`'+json.dumps(reports['api'],ensure_ascii=False)+'`。']
    (OUT/'实验报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    plot(reports)


def plot(reports):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams['font.sans-serif']=['Microsoft YaHei','SimHei']
    plt.rcParams['axes.unicode_minus']=False
    fig,axs=plt.subplots(1,3,figsize=(15,4.7))
    arms=['current','direct','direct_gated','structured','structured_gated']
    short=['现有补全','直接解析','直接＋校验','规范解析','规范＋校验']
    bars=axs[0].bar(range(5),[reports[a]['overall']['strict_pass'] for a in arms],color=['#9099a2','#efae68','#f3ca9d','#4e93bf','#1b687e'])
    axs[0].set_xticks(range(5),short,rotation=25,ha='right');axs[0].set_ylim(0,90)
    axs[0].set_ylabel('严格通过任务数 / 80');axs[0].set_title('(a) 需求约束严格正确性')
    for bar in bars:axs[0].text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,str(int(bar.get_height())),ha='center')
    pos=np.arange(5)
    for j,arm in enumerate(['direct','structured_gated']):
        vals=[reports[arm]['by_category'][c]['strict_pass'] for c in CATEGORIES]
        axs[1].bar(pos+(j-.5)*.34,vals,width=.34,label=LABELS[arm],color=['#efae68','#1b687e'][j])
    axs[1].set_xticks(pos,['明确','改写','缺失','歧义','冲突']);axs[1].set_ylim(0,18)
    axs[1].set_ylabel('严格通过任务数 / 16');axs[1].set_title('(b) 分类别表现');axs[1].legend(fontsize=9)
    s=reports['clarification'];vals=[s['before_same_final_target']['strict_pass'],s['after']['strict_pass']]
    bars=axs[2].bar(['补充回答前','脚本澄清后'],vals,color=['#a6b6c4','#1b687e']);axs[2].set_ylim(0,36)
    axs[2].set_ylabel('完整意图恢复任务数 / 32');axs[2].set_title('(c) 固定回答脚本澄清')
    for bar in bars:axs[2].text(bar.get_x()+bar.get_width()/2,bar.get_height()+.5,str(int(bar.get_height())),ha='center')
    fig.text(.5,.015,'80条合成需求，16个任务组；同一模型，单次采样；澄清采用固定回答脚本。',ha='center',fontsize=10,color='#555555')
    fig.tight_layout(rect=(0,.04,1,1));fig.savefig(OUT/'结果图.png',dpi=190);fig.savefig(OUT/'结果图.svg');plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['prepare','test','run','report'])
    parser.add_argument('--workers',type=int,default=6);args=parser.parse_args()
    if args.command=='prepare':prepare();print('Frozen 80 cases and protocol.',flush=True)
    elif args.command=='test':tests()
    elif args.command=='run':run(args.workers)
    else:report()
