"""Human-reviewed, database-first aircraft collection and auditable deduplication."""
from matched_research import *
from matched_review import topics_from_cache
from evaluate import matches,db_identity
from collections import Counter

# Reviewed actual builds, purchased kits and installed configurations. Proposed
# purchases, quoted third-party configurations and generation conflicts excluded.
KEEP=set(map(int,'''973 2319 2629 2847 3230 3443 4147 5293 6437 8945 9081 9754 10856 12652 13816 16117 18956 19763 20788 23532 23870 26129 26133 26180 27747 30273 30433 31631 33196 33234 33624 34805 36730 36921 39008 42202 42419 43016 43604 43869 44218 49158 53839 55862 57131 57225 57303 60437 60563 60981 63453 64660 64786 66206 68232 68290 70275 72954 73128 73784 79399 80324 80581 81739 83022 83248 87353 87408 89130 90098 90152 90342 91409 91422 93512 95098 99685 99715 99924 100654 101115 106273 106441 107555 108450 110686 110873 111454 111591 111616 112193 114608 115945 116742 118070 118728 120080 120700 125568 128728 128738 129749 130270 130522 130636 131743 131963 132224 132538 132570 132942 135811 136298 136816 137072 138678 139697 140356 140955 142122 142420 142800 143536 143577 144558 145394 145429 145441 145792 145881'''.split()))
EXCLUDE={1625:'来源明确标II，库中仅X2212基础标签，代际未验证',117575:'来源明确标II，代际未验证',114427:'来源明确标V3，代际未验证',125796:'来源明确标V3，代际未验证',22396:'地面机器人，不是无人机',20354:'只有独立电机/电调故障，未公开整机',5044:'新订购物料清单，未证实完成装机',24360:'只有电调固件讨论；同作者整机见33624',33039:'电调讨论；同作者整机见33624',41579:'计划构建，非装机证据',41825:'电机销售广告，非整机',42177:'命中型号出现在拟选方案中，不能关联到此前实飞机',49193:'同作者同配置，合并49158',61580:'拟更换电机的可行性讨论',77296:'零件出售，非整机',91543:'品牌未明示；同作者装机见90152',93674:'品牌未明示；同作者完整清单见95098',94329:'作者未明确电机品牌，不按RS2205推定EMAX',95533:'后续作者称U8 XL，且MN1010为提议升级；型号有冲突',97402:'仅获赠机架、电机，完整装机未证实',99930:'明确为理论方案/计划采购，且U7代际不统一',110052:'比较拟选电机，不是已安装配置',114120:'购入电调但未证明完整装机',114179:'明确未来制造和计划选型',119369:'电机品牌未明示，不据MN4014猜测品牌',119752:'作者电机品牌未明示',124772:'作者只写X2212，品牌未明示',131233:'引用另一位用户配置，不是发帖者装机',133404:'计算预计悬停时间，不是实测',136557:'电机电调配置讨论，缺整机证据',137353:'型号命中位于他人建议/引用，不能确认为作者实装',145165:'明确仍在设计阶段且尚未购买',145465:'品牌未明示',8098:'电机品牌未明示',3982:'电机品牌未明示',111390:'电机品牌未明示',102111:'电机品牌未明示'}

NAMES={973:'wolke 航拍六旋翼',2319:'DJI F550 加长臂六旋翼',2629:'X525 自制四旋翼',2847:'RCTimer X800 六旋翼',3230:'Dale 大型视频四旋翼',3443:'HX575 科研四旋翼',4147:'850mm 碳纤维四旋翼',5293:'自制 X8 共轴八旋翼',9081:'F450 克隆机架四旋翼',9754:'Tarot 680Pro 六旋翼',13816:'Tarot 650 Sport 加长臂航拍机',16117:'Tarot 650 Sport 自动航线机',18956:'rob215 长航时航拍四旋翼',19763:'Mini Talon QuadPlane 改装',20788:'11kg 载荷 X8 共轴八旋翼',23532:'Parkzone Habu EDF QuadPlane',23870:'HobbyKing Bix3 QuadPlane 推进改装',26133:'Tarox XS690 四旋翼',30273:'MT3520 动力自制 Quad X',30433:'FT Bronco 推力矢量尾座 VTOL',31631:'Foxtech Hover 1 四旋翼',33196:'glacier051 换架六旋翼',33234:'RS2205 小型四旋翼',33624:'Vulcan 六旋翼',34805:'自制铝管双倾转翼 VTOL',36730:'1.25kg X2212 四旋翼',42419:'CubCopter / SuperCubCopter 钢管原型',43604:'TBS Discovery 特技四旋翼',43869:'F450 碳管改装四旋翼',49158:'Walter 学校科研六旋翼',53839:'光流与激光雷达六旋翼',57131:'Diatone White Sheep 500 长航时四旋翼',60437:'Tarot FY690S + Navio2 六旋翼',60563:'13kg U8 II 共轴八旋翼',60981:'太阳能 300km / 7h 固定翼',63453:'Tarot Iron Man FY650',64660:'MN5008 自制八旋翼',64786:'Believer 1960 固定翼',66206:'Tarot 680 长航时六旋翼',68232:'Tarot Ironman 650 航拍机',68290:'Skywalker 1880 QuadPlane 机翼',70275:'MN801S 大载荷四旋翼',72954:'Hexsoon TD-650 导航改装机',73784:'MN4004 搜救原型机',79399:'Foxtech H1 测绘四旋翼',80324:'Eclipson E-VTOL 双发尾座机',80581:'Tarot X680 / 690 载荷四旋翼',83022:'T-DRONES M1000',83248:'Finwing VTBIRD 倾转 VTOL',87408:'MN4014 动力 VTOL 改装',89130:'MN601S 12S 科研四旋翼',90098:'900mm / 18英寸桨四旋翼',90152:'MN501S 10kg 六旋翼装机',90342:'U10 II 14kg 四旋翼',91422:'1026mm / 57分钟四旋翼',93512:'640mm 自制碳纤维四旋翼',95098:'MN7005 6kg 四旋翼',99715:'MN5008 折叠桨四旋翼',99924:'MFE Fighter VTOL 改装',101115:'750mm U5 4.3kg 四旋翼',106273:'T-DRONES T1500 六旋翼',108450:'2.2m P80 III 24kg 八旋翼',110686:'E800 改 MN3510 动力四旋翼',110873:'Yangda M2 机架 P80 III 改装机',111454:'MN501S 八旋翼装机',111616:'Mini Talon QuadPlane 尾推配置',112193:'AtomRC Dolphin 白色 VTOL / Jose 版',115945:'750mm 测绘四旋翼',118070:'Tarot 650 Sport / FossilRider 航拍机',128738:'Jetson Nano / Pixracer Pro 四旋翼',129749:'MN4014 / Cube Black 四旋翼',130522:'2.7kg 室内深度相机四旋翼',130636:'24英寸桨 MN5008 四旋翼',131743:'Tarot X4 / MN6007 II 改装',131963:'Tarot 680 Pro / MN3110 六旋翼',132538:'3D打印 Cobra VTOL 尾推配置',132570:'X4108S 2.7kg 四旋翼',132942:'Tarot 680 Pro / MN5008 六旋翼',136298:'MFE Believer 双发固定翼',137072:'Holybro X650 / Simon 装机',139697:'Holybro X650 / Jerad 装机',140356:'ArduPilot + BlueOS 航拍原型机',140955:'Holybro X650 / Rashed 装机',143536:'900mm 测绘与投送四旋翼',143577:'MN801S 海边试飞六旋翼',145441:'1570mm / 25kg Hexa X',145881:'F450 + RPi 5 视觉精确悬停机'}

FLIGHT_GOOD={4147,57131,66206,42419,68290,140356,30433,112193,60981}
ASSEMBLING={3443,19763,23532,23870,27747,33196,36921,49158,89130,90098,90152,111454,111616,131963,132538,132942,139697,140955,128738,142420,2319}
SEPARATE={19763,23870,33196,34805,83248,60437,66206}
def brand_confirmed(t,m):
 owner=t['posts'][0]['username'];body=t['title']+' '+' '.join(p['body']for p in t['posts']if p['username']==owner)
 pat={'T-MOTOR':r't[ -]?motors?|tiger','SunnySky':r'sunny[ -]?sky','EMAX':r'emax'}[m['brand']]
 return bool(re.search(pat,body,re.I))
def main():
 catalog=json.loads((OUT/'database_catalog.json').read_text(encoding='utf-8'))
 topics={t['id']:t for t in topics_from_cache()};reviews=json.loads((OUT/'review_candidates.json').read_text(encoding='utf-8'))
 grouped={};excluded=[]
 for tid in sorted({r['topic_id']for r in reviews}):
  rs=[r for r in reviews if r['topic_id']==tid]
  if tid not in KEEP:
   excluded.append(dict(topic_id=tid,url=rs[0]['url'],title=rs[0]['title'],reason=EXCLUDE.get(tid,'待进一步核实，未纳入主表')));continue
  t=topics[tid]
  # Use the earliest disclosed installed motor, not a replacement proposed later.
  chosen=rs[0];hits=chosen['hits']
  if tid==83248:hits=sorted([h for h in hits if (h['motor']['model'],h['motor']['kv'])in [('X4108S',480),('V4006',380)]],key=lambda h:h['motor']['model']!='X4108S')
  if tid==112193:hits=[h for h in hits if h['motor']['brand']=='EMAX']
  hits=[h for h in hits if brand_confirmed(t,h['motor'])]
  if not hits:
   excluded.append(dict(topic_id=tid,url=chosen['url'],title=t['title'],reason='作者文字未明确电机品牌；严格排除'));continue
  motor={k:hits[0]['motor'][k]for k in ['brand','model','kv']}
  ident=db_identity(motor);owner=t['posts'][0]['username'];key=(owner,ident,tid if tid in SEPARATE else None)
  if key in grouped:
   r=grouped[key];r['related_topics'].append(dict(id=tid,title=t['title'],url=t['url']));r['evidence'].extend(dict(url=x['url'],quote=h['quote'],source=x['source'],post=x['post_number'])for x in rs for h in x['hits']if db_identity(h['motor'])==ident)
   r['source_posts'].extend(dict(url=x['url'],body=x['body'])for x in rs)
   continue
  body=' '.join(p['body']for p in t['posts']if p['username']==owner)
  aircraft=NAMES.get(tid,owner+' 自制无人机')
  if re.search('VTOL|QuadPlane|VTBIRD|Tilt.Wing|E-VTOL',aircraft,re.I):form='VTOL / 固定翼复合构型'
  elif '固定翼'in aircraft:form='固定翼'
  elif re.search('octoquad|X8',aircraft,re.I):form='共轴八旋翼'
  elif '六旋翼'in aircraft:form='六旋翼'
  elif '八旋翼'in aircraft or re.search(r'octocopter|large octo|octorotor',t['title'],re.I):form='八旋翼'
  elif '四旋翼'in aircraft or re.search(r'\bquad(?:copter)?\b',t['title']+' '+chosen['body'],re.I):form='四旋翼'
  else:form='构型以原文为准'
  use='飞控与推进系统调试；具体业务用途未公开'
  if re.search('mapping|survey',body,re.I):use='测绘 / 自动航线试验'
  elif re.search('search.and.rescue|SAR platform',body,re.I):use='搜救原型验证'
  elif re.search('photography|gopro|video platform|camera.*gimbal',body,re.I):use='航拍 / 视频平台'
  elif re.search('indoor|depth camera',body,re.I):use='室内视觉导航科研'
  elif re.search('payload|cargo',body,re.I):use='载荷平台 / 载荷飞行试验'
  elif form.startswith('VTOL'):use='垂直起降改装 / 飞控研发'
  status='作者报告实飞问题 / 故障' if tid not in ASSEMBLING else '已装机或在建；未证明完成实飞'
  if tid in FLIGHT_GOOD:status='作者报告已飞；性能未经独立复核'
  r=dict(case_id='',primary_topic_id=tid,aircraft=aircraft,source_title=t['title'],owner=owner,form=form,use=use,
   use_basis='依据作者公开描述归纳；未说明的业务用途保持未知',status=status,motor=motor,
   motor_groups=[{k:h['motor'][k]for k in ['brand','model','kv']}for h in hits],
   related_topics=[dict(id=tid,title=t['title'],url=t['url'])],
   evidence=[dict(url=chosen['url'],quote=h['quote'],source=chosen['source'],post=chosen['post_number'])for h in hits],
   source_posts=[dict(url=x['url'],body=x['body'])for x in rs],
   published_facts=[x.group(0)for x in re.finditer(r'.{0,80}(?:AUW|weight|hover|flight time|\d\s*kg|\d+\s*min|battery|propeller).{0,180}',chosen['body'],re.I)],
   matching_notes=['按品牌、型号、KV匹配；忽略空格、大小写和常规连接符；保留II、V2等代际',
    '数字绕组后缀如MN3110-26不作为代际；源文与库标签同时展示'],
   evaluation=None)
  grouped[key]=r
 cases=list(grouped.values())
 # Reuse already preserved manufacturer evidence for the three exact matches.
 prior=ROOT/'output/uav-motor-benchmark-20261023'
 old=[json.loads(l)for l in (prior/'cases.jsonl').read_text(encoding='utf-8').splitlines()]
 for old_id in ['UAV-077','UAV-096','UAV-098']:
  o=next(r for r in old if r['case_id']==old_id);s=o['source'];p=prior/'sources'/s['cache_file']
  source=dict(url=s['url'],path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),locator=s['locator'])
  r=dict(case_id='',primary_topic_id=old_id,aircraft=('Holybro X650 标准套件'if old_id=='UAV-077'else o['aircraft_model']),source_title=o['aircraft_model'],owner='manufacturer',form='四旋翼'if old_id=='UAV-077'else '六旋翼',use=o['use_category'],use_basis='厂家产品定位',status='厂家公开整机配置',motor={k:o['motor'][k]for k in ['brand','model','kv']},motor_groups=[{k:o['motor'][k]for k in ['brand','model','kv']}],related_topics=[],evidence=[dict(url=s['url'],quote=q,source=source)for q in s['motor_evidence']],source_posts=[dict(url=s['url'],body='\n'.join(s['motor_evidence']+s['weight_evidence']+s['endurance_evidence']))],published_facts=s['weight_evidence']+s['endurance_evidence'],matching_notes=o['source_notes'],evaluation=None)
  if old_id=='UAV-077':r['evaluation']=dict(tier='厂家悬停条件',axes=4,props_per_axis=1,weight_kg=3.2,time_min=30,battery_type=0,purpose=0,basis='套件2000g+同页6S10000mAh电池1200g；厂家30min无附加载荷悬停',source_url=s['url'])
  cases.insert(0,r)
 # A fourth official matched aircraft, with explicit version/winding alias.
 official=json.loads((OUT/'official_builds.json').read_text(encoding='utf-8'))
 f=next(r for r in official if 'falcon_vertigo' in r['url'])
 cases.append(dict(case_id='',primary_topic_id='PX4-FALCON',aircraft='Falcon Vertigo Hybrid VTOL / Dropix',source_title='PX4 官方组装指南',owner='PX4',form='VTOL / 固定翼复合构型',use='GoPro 航拍 / 垂直起降研发',use_basis='PX4原文',status='官方公开套件与组装教程',motor=dict(brand='T-MOTOR',model='MT2216 V2.0',kv=900),motor_groups=[dict(brand='T-MOTOR',model='MT2216 V2.0',kv=900)],related_topics=[],evidence=[dict(url='https://docs.px4.io/main/en/frames_vtol/vtol_quadplane_falcon_vertigo_hybrid_rtf_dropix',quote=next(l for l in f['text'].splitlines()if 'Tiger Motor MT-'in l),source=f['source'])],source_posts=[dict(url=f['url'],body=f['text'])],published_facts=['4个升力电机；4S 3700mAh；尾推电机型号未披露'],matching_notes=['显式别名：Tiger Motor→T-MOTOR；MT-2216-11→MT2216（-11为绕组标记）；V2→V2.0；同为900KV','只匹配升力组，尾推不在本记录的匹配声明内'],evaluation=None))
 # Only source-backed conditions. Flight times are proxies, not hover ground truth.
 tasks={18956:dict(tier='故障诊断悬停片段',axes=4,props_per_axis=1,weight_kg=2.5,time_min=10,battery_type=0,purpose=3,basis='2500g AUW；作者10min Loiter后电机过热；这是故障时长，不是续航极限'),
  10856:dict(tier='故障诊断飞行片段',axes=8,props_per_axis=1,weight_kg=2.67,time_min=10,battery_type=0,purpose=0,basis='AUW2670g；约10min AutoTune飞行至电池failsafe，普通飞行时间代理'),
  57131:dict(tier='正常飞行航时代理',axes=4,props_per_axis=1,weight_kg=1.22,time_min=25,battery_type=2,purpose=0,basis='AUW1220g；Titan4S5200mAh Li-ion；作者称Easily25+minute flight time'),
  66206:dict(tier='正常飞行航时代理',axes=6,props_per_axis=1,weight_kg=2.9,time_min=18,battery_type=0,purpose=0,basis='现有AUW约2.9kg；4S10400mAh；安全飞行航时约18min；没有用升级后预计3.5kg或目标40min'),
  91422:dict(tier='有故障的飞行航时代理',axes=4,props_per_axis=1,weight_kg=6.5,time_min=57,battery_type=0,purpose=0,basis='规格同列Weight6500gr、6S22000mAh、Duration57min；降落振荡；不是独立测得悬停'),
  145441:dict(tier='故障诊断飞行片段',axes=6,props_per_axis=1,weight_kg=25,time_min=10,battery_type=0,purpose=7,basis='约25kgAUW；约10min航线段；航向持续漂移，取已报告测试片段，不是极限航时')}
 for i,r in enumerate(cases,1):
  r['case_id']=f'DBM-{i:03d}'
  r['main_sample']=r['status']!='已装机或在建；未证明完成实飞'
  tids=[x['id']for x in r['related_topics']]
  for tid,task in tasks.items():
   if tid in tids:
    r['evaluation']={**task,'source_topic_id':tid,'source_url':next(x['url']for x in r['related_topics']if x['id']==tid)}
  r['coverage']={}
  r['motor_count']={'四旋翼':4,'六旋翼':6,'八旋翼':8,'共轴八旋翼':8}.get(r['form'])
  r['matched_role']='已声明电机组；未声明的其它推进组不作覆盖承诺'
  if r['primary_topic_id'] in [19763,23532,'PX4-FALCON']:r['motor_count']=4;r['matched_role']='升力电机组；尾推/EDF不纳入该匹配声明'
  if r['primary_topic_id'] in [23870,111616,132538]:r['motor_count']=1;r['matched_role']='尾推电机；升力组不纳入该匹配声明'
  if r['primary_topic_id'] in [30433,80324]:r['motor_count']=2
  if r['primary_topic_id']==112193:r['motor_count']=3
  if r['primary_topic_id']==83248:r['motor_count']=4;r['matched_role']='前2个X4108S KV480 + 后2个V4006 KV380；两组均在全库'
  if any('antigravity' in e['quote'].lower()for e in r['evidence']):r['matching_notes'].append('源写Antigravity，按声明的MN型号+KV对库；库中未注明同代曲线，不能证明性能曲线相同')
  for mode in ['0','9']:
   hits=[d for d in catalog[mode]if matches(r['motor'],d)]
   groups=[dict(motor=g,matches=[d for d in catalog[mode]if matches(g,d)])for g in r['motor_groups']]
   r['coverage'][mode]=dict(covered=all(g['matches']for g in groups),combinations=len(hits),db_labels=sorted({h['MotorModel']for h in hits}),matches=hits,groups=groups)
  assert r['coverage']['9']['covered'],(r['case_id'],r['motor'])
 (OUT/'cases.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False)for r in cases)+'\n',encoding='utf-8')
 (OUT/'excluded.json').write_text(json.dumps(excluded,ensure_ascii=False,indent=2),encoding='utf-8')
 main_cases=[r for r in cases if r['main_sample']]
 stats=dict(cases=len(cases),main_cases=len(main_cases),pending_cases=len(cases)-len(main_cases),main_default_covered=sum(r['coverage']['0']['covered']for r in main_cases),main_motor_identities=len({db_identity(r['motor'])for r in main_cases}),motor_identities=len({db_identity(r['motor'])for r in cases}),brands=dict(Counter(r['motor']['brand']for r in cases)),main_brands=dict(Counter(r['motor']['brand']for r in main_cases)),default_covered=sum(r['coverage']['0']['covered']for r in cases),all_covered=len(cases),status=dict(Counter(r['status']for r in cases)),form=dict(Counter(r['form']for r in cases)),test_cases=sum(r['evaluation']is not None for r in cases),excluded_topics=len(excluded),forum_topics_fetched=len(topics),source_topics_included=len({x['id']for r in cases for x in r['related_topics']}),deduplication='同作者+电机品牌型号KV合并；明确不同命名机架可分别保留。合并后为配置记录数，不声称独立平台数。',catalog_sha256=hashlib.sha256((OUT/'database_catalog.json').read_bytes()).hexdigest())
 (OUT/'collection_summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
