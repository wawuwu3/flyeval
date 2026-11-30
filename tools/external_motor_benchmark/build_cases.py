"""Curated, source-backed configurations. Missing facts remain missing.

Indices refer to the frozen candidates.json generated from manufacturer catalogues.
Commercial camera/receiver packages are not separate cases. Genuine motor/KV or
airframe versions may be separate configurations, with a shared platform_group.
"""
import hashlib
import json
import re
from pathlib import Path
from collect_sources import OUT, RAW, clean

CANDIDATES=json.loads((OUT/'candidates.json').read_text(encoding='utf-8'))
PAGES={r['source']:r for r in json.loads((OUT/'aircraft_fast.json').read_text(encoding='utf-8'))}
DOMAINS={'betafpv':'https://betafpv.com','darwin':'https://darwinfpv.com','holybro':'https://holybro.com','sub250':'https://sub250.com'}
CASES=[]

def norm(s):return re.sub(r'[^a-z0-9.]','',str(s).lower())

def excerpts(body, pattern, limit=6):
 lines=body.splitlines();out=[]
 for i,line in enumerate(lines):
  if re.search(pattern,line,re.I):
   value=' '.join(lines[max(0,i-1):i+3])[:600]
   if value not in out:out.append(value)
 return out[:limit]

def add(src,brand,model,kv,group,use,variant='',**fields):
 if isinstance(src,int):
  r=CANDIDATES[src];source=r['source'];domain=DOMAINS[source.split('_')[0]]
  url=domain+'/products/'+r['handle'];cache=source+'.txt';locator='products[handle='+r['handle']+'].body_html'
 else:
  r=PAGES[src];source=src;url=r['url'];cache=source+'.txt';locator='#tab-description'
 body=r['body'];model_token=norm(model)
 # For motor series with descriptive names, require the supplied evidence token.
 token=fields.pop('evidence_token',model)
 assert norm(token) in norm(body),(r['title'],token)
 if kv is not None:assert str(kv) in norm(body),(r['title'],kv)
 motor_hits=excerpts(body,r'motor|\bkv\b|[0-9]kv|kv[0-9]',10)
 row=dict(case_id=f'UAV-{len(CASES)+1:03d}',manufacturer=r.get('vendor') or source.split('_')[0],
  aircraft_model=r['title']+(f' / {variant}' if variant else ''),platform_group=group,use_category=use,
  use_basis='按厂家产品用途/系列定位归类，不代表全部使用场景',configuration_kind='factory_configuration',
  motor=dict(brand=brand,model=model,kv=kv,count=4,count_basis='整机四旋翼构型；有明确数量时以厂家清单为准'),
  axes=4,props_per_axis=1,propeller_model=None,propeller_diameter_in=None,battery_description=None,
  battery_type=0,empty_weight_kg=None,allup_weight_kg=None,max_takeoff_weight_kg=None,payload_kg=None,
  endurance_min=None,endurance_kind='not_recorded',endurance_conditions=None,
  weight_basis=None,wheelbase_mm=None,source_notes=[],
  source=dict(url=url,cache_file=cache,locator=locator,
   sha256=hashlib.sha256((RAW/cache).read_bytes()).hexdigest(),
   motor_evidence=motor_hits,weight_evidence=excerpts(body,r'weight|payload|take.off',6),
   endurance_evidence=excerpts(body,r'hover|flight time|hovering|endurance|battery life',6),
   battery_prop_evidence=excerpts(body,r'^prop|^battery|^recommend.*battery',5)))
 row.update(fields)
 # Keep model facts separate from the actual input passed to the recommender.
 if row['allup_weight_kg'] is not None and row['endurance_min'] is not None:
  if row['allup_weight_kg']<0.5:
   row['evaluation_tier']='outside_ui_weight_range'
  elif row['endurance_kind']=='hover' and not row.get('condition_mismatch'):
   row['evaluation_tier']='source_hover_with_standard_environment'
  else:row['evaluation_tier']='exploratory_flight_time_or_condition_proxy'
 else:row['evaluation_tier']='insufficient_mass_or_endurance'
 CASES.append(row);return row

def c(i,brand,model,kv,group,use,variant='',**kw):return add(i,brand,model,kv,group,use,variant,**kw)

# 34 BETAFPV configurations: distinguish real motor/KV options, collapse kit bundles.
BETA=[
 (6,'1103',10500,'aquila20','入门训练'),
 (7,'0802',28000,'air75-ii','竞速','Champion'),
 (7,'0802',25000,'air75-ii','竞速','Racing'),
 (7,'0802',22000,'air75-ii','自由飞','Freestyle'),
 (8,'0702',36000,'air65-ii','竞速','Champion'),
 (8,'0702',30000,'air65-ii','竞速','Racing'),
 (8,'0702',25000,'air65-ii','自由飞','Freestyle'),
 (9,'1102',21000,'meteor75-pro-p1','微型高清航拍','21000KV'),
 (11,'LAVA 1104',5500,'pavo20-pro-ii','影视航拍','4S'),
 (11,'LAVA 1104',7200,'pavo20-pro-ii','影视航拍','3S'),
 (14,'LAVA 1102',14000,'pavo-pico-ii','微型高清航拍'),
 (15,'1102',14000,'pavo-pico','微型高清航拍'),
 (16,'1102',22000,'meteor75-pro-2022','自由飞'),
 (17,'LAVA 1104',7200,'pavo20-pro','影视航拍'),
 (19,'1102',22000,'meteor75-pro-o4','微型高清航拍'),
 (20,'0802SE',19500,'meteor65-pro-o4','微型高清航拍'),
 (21,'1404',4500,'beta95x-v3','影视航拍'),
 (22,'0802SE',23000,'air75','自由飞'),
 (23,'0702SE II',27000,'air65','竞速','Racing'),
 (23,'0702SE II',23000,'air65','自由飞','Freestyle'),
 (24,'1103',11000,'cetus-x-hd','入门训练'),
 (26,'LAVA 2006',2400,'pavo35','影视航拍'),
 (27,'1506',4200,'pavo25-v2','影视航拍'),
 (28,'1102',18000,'aquila16','入门训练'),
 (30,'1103',8500,'pavo20','影视航拍'),
 (33,'1102',21000,'meteor75-pro-current','自由飞'),
 (34,'1404',3800,'twig-xl','自由飞'),
 (36,'1103',11000,'meteor85-2022','自由飞'),
 (40,'1103',11000,'cetus-x','入门训练'),
 (42,'1404',4500,'pavo25','影视航拍'),
 (43,'2204',2400,'pavo360','全景摄影'),
 (44,'0802SE',19500,'meteor65-pro-2022','自由飞'),
 (45,'1102',18000,'cetus-pro','入门训练'),
 (47,'1404',3800,'x-knight35','自由飞'),
]
for item in BETA:
 i,m,k,g,u,*v=item
 # Series prefixes and table layout may separate the name from its stator size.
 token=re.search(r'\d{4}(?:SE)?',m).group(0)
 c(i,'BETAFPV',m,k,'betafpv/'+g,u,v[0] if v else '',evidence_token=token)

# Same-page primary specification values, never the neighbouring comparison model.
BS={
 6:('Gemfan2218-3',2.2,'2S HV1100mAh',None,None,10),
 7:('GF1614-3',1.6,'1S480/580mAh',None,None,None),
 8:('GF1207-3 (Champion/Racing) / GF1219S-3 (Freestyle)',1.2,'1S280/320mAh',None,None,None),
 9:('Gemfan45mm-3',45/25.4,'1S580mAh',.0375,None,5.5),
 11:('GF D2.2-3',2.2,'4S580mAh(5500KV) / 3S580mAh(7200KV)',.1162,None,None),
 14:('GF45mm-3',45/25.4,'2S550mAh',.059,None,6+10/60),
 15:('GF45mm-3',45/25.4,'2S450mAh',.0712,None,None),
 16:('Gemfan45mm-3',45/25.4,'1S550mAh',.031,None,6.5),
 17:('Gemfan2218-3',2.2,'3S LAVA LiPo',None,None,None),
 19:('Gemfan45mm-3',45/25.4,'1S550mAh',.0372,None,5.5),
 20:('Gemfan35mm-3',35/25.4,'1S280/320mAh',.02853,None,2+40/60),
 21:('Gemfan D63-3',63/25.4,'4S450mAh',.0991,None,4.5),
 22:('Gemfan40mm-2',40/25.4,'1S480/580/680mAh',.021,None,None),
 23:('GF1219S-3',31/25.4,'1S280/320mAh',.0173,None,None),
 24:('Gemfan2020-4',2,'2S450mAh',.065,.092,None),
 26:('Gemfan D90S-3',90/25.4,'6S1100mAh',None,None,None),
 27:('GF D63-3',63/25.4,'4S850mAh',None,None,None),
 28:('Beta45mm-3',45/25.4,'1S1100mAh',.0471,.0725,None),
 30:('GF2015-2',2,'3S450mAh',.05451,None,5),
 33:('Gemfan45mm-3',45/25.4,'1S580mAh',.0305,None,6.5),
 34:('Gemfan3520-3',3.5,'4S450mAh',.111,None,3),
 36:('Gemfan2015-2',2,'2S450mAh',.04385,None,7),
 40:('Gemfan2020-4',2,'2 x 1S450mAh',.055,None,5),
 42:('Gemfan D63-3',63/25.4,'4S850mAh',.1533,None,None),
 43:('GF D76-5',76/25.4,'3S850mAh；页面motor额定标注6S，不代表实际供电6S',.326,None,5),
 44:('35mm-3',35/25.4,'1S300mAh',.02301,None,4.5),
 45:('40mm-3',40/25.4,'1S LiPo',.03319,None,4),
 47:('HQ3520-3',3.5,'4S750mAh',.1429,None,4),
}
for row,item in zip(CASES,BETA):
 i=item[0];p,d,b,e,w,t=BS[i]
 row.update(propeller_model=p,propeller_diameter_in=d,battery_description=b,empty_weight_kg=e,
  allup_weight_kg=w,endurance_min=t,endurance_kind='flight_unspecified' if t is not None else 'not_recorded',
  weight_basis='厂家不含电池重量；不同图传的质量选择已在原始证据中保留' if e else None)
 if i==30:row['source_notes'].append('54.51g还不含Air Unit，不能作为完整机空重或起飞重量')
 if i==45:row['source_notes'].append('厂家写Takeoff weight33.19g但括号注明without battery，按不含电池质量处理')
 if i==11:
  row['endurance_min']=8.5 if row['motor']['kv']==5500 else 7.5
  row['endurance_kind']='flight_unspecified'
 if i==47:row['source_notes'].append('航时区分11–13min平稳飞行与4–6min自由飞；此记录取自由飞下限4min')

# 25 DarwinFPV aircraft, with no speculative KV values when only stator/series is public.
DARWIN=[
 (53,'1504',4650,'cineape25-ii','影视航拍'),(55,'4320',None,'toruk15','载荷飞行'),
 (56,'2507',None,'apestyled6','自由飞'),(57,'2507',None,'apestylex6','自由飞'),
 (58,'2507',None,'apestylex5','自由飞'),(59,'2507',None,'apestyled5','自由飞'),
 (60,'Bling 1104',None,'babyape-iii3','入门训练'),(61,'Bling 1103',None,'babyape-iii2','入门训练'),
 (62,'Bling 1504',None,'babyape-iiipro','入门训练'),(65,'Bling 1103',None,'cineape20','影视航拍'),
 (66,'4320',None,'toruk13','载荷飞行'),(67,'2807',1300,'mak4','远航FPV'),
 (68,'3115',None,'x10','载荷飞行'),(70,'1504',None,'foldape4','远航FPV'),
 (71,'2006',None,'cineape35','影视航拍'),(73,'2307.5',None,'hulk-ii','水上运动拍摄'),
 (74,'2812',None,'x9','载荷飞行'),(76,'1504',None,'babyape-ii','自由飞'),
 (77,'1103',8000,'tinyape25-avatar','自由飞'),(79,'HULK 2204.5',None,'hulk','水上运动拍摄'),
 (80,'1504',3600,'cineape25','影视航拍'),(82,'1103',None,'tinyape-hd','自由飞'),
 (83,'2307.5',None,'johnny5','自由飞'),(84,'1203',5000,'babyape-prov4','入门训练'),
 (86,'2507',None,'darwin129','远航FPV'),
]
for i,m,k,g,u in DARWIN:
 r=c(i,'DarwinFPV',m,k,'darwin/'+g,u,evidence_token=re.search(r'\d{4}(?:\.\d+)?',m).group(0))
 if i in (55,66):
  r.update(payload_kg=6,endurance_min=7,endurance_kind='flight_unspecified',input_weight_mode='payload',
   endurance_conditions='厂家明确6kg载荷飞行7min，但未说明为悬停；采用项目载荷模式作探索测试',
   battery_description='12S；容量未公开',propeller_model='GEMFAN X-CLASS1308',propeller_diameter_in=13)
 if i==55:r['source_notes'].append('机型名称15-inch但装箱桨为1308；保留厂商页面差异，不据此推断15英寸实测桨')

# 17 iFlight airframes/configurations, excluding receiver and RTF bundles.
IFLIGHT=[
 ('Chimera-CX10-ECO-6S-Pro2067','XING-E 3314',900,'chimera-cx10','远航FPV',1.706,20,2,False),
 ('Chimera7-ECO-6S-Pro2066','XING-E 2809',1250,'chimera7-eco','远航FPV',None,30,2,False),
 ('Chimera7-Pro-V2-6S-O4-HD-Pro2259','XING2 2809',1250,'chimera7-pro-v2','远航FPV',None,30,2,False),
 ('Chimera9-ECO-6S-Pro2068','XING-E 2809',800,'chimera9-eco','远航FPV',1.617,20,2,False),
 ('CineFlow5-6S-HD-Pro2264','XING2 2207',2050,'cineflow5','影视航拍',.741,12,0,False),
 ('CineLR-7-6S-HD-Pro2265','XING2 2809',1250,'cinelr7','影视航拍',1.628,25,2,False),
 ('Helion-10-O4-6S-HD-Pro2325','Helion 10 3110',900,'helion10','远航FPV',1.912,30,2,False),
 ('Helion-Pro-O4-6S-HD-Pro2313','Helion 10 3110',900,'helion-pro','远航FPV',1.903,26,0,False),
 ('Nazgul-DC5-ECO-6S-O4-HD-Pro2263','XING-E Pro 2207',1800,'nazgul-dc5','自由飞',.675,11.5,0,True),
 ('Nazgul-Evoque-F5-V2-6S-O4-HD-Pro2260','XING2 2207',1750,'nazgul-f5-v2','自由飞',.695,11.5,0,True),
 ('Nazgul-Evoque-F5-V2-6S-Pro1954','XING-E Pro 2207',1800,'nazgul-f5-v2','自由飞',.644,11.5,0,True),
 ('Nazgul-Evoque-F5-V3-O4-6S-HD-Pro2397','XING2 2207',1750,'nazgul-f5-v3','自由飞',.736,12,0,False),
 ('Nazgul-Evoque-F6-V2-6S-O4-HD-Pro2261','XING2 2506',1500,'nazgul-f6-v2','自由飞',.710,8.5,0,False),
 ('Nazgul-Evoque-F7-Longrange-Pro2410','XING2 2809',1250,'nazgul-f7','远航FPV',1.620,25,2,False),
 ('Nazgul-XL5-ECO-6S-Pro2193','XING-E Pro 2207',1800,'nazgul-xl5','自由飞',.652,11.5,0,True),
 ('Taurus-X8-Pro-Max-V2-Pro3808','XING2 3616',760,'taurus-x8-pro-max-v2','电影机搭载',6.200,25,0,False),
 ('Taurus-X8-V3-O3-HD-Cinelifter-BNF-Pro1973','XING2 3110',1250,'taurus-x8-v3','电影机搭载',4.872,5.5,0,False),
]
for handle,m,k,g,u,w,t,b,mismatch in IFLIGHT:
 r=add('ifair_'+handle,'iFlight',m,k,'iflight/'+g,u,allup_weight_kg=w,endurance_min=t,
  endurance_kind='hover',battery_type=b,condition_mismatch=mismatch,
  weight_basis='厂家起飞重量；Taurus X8 V3另加厂家明确的2kg电影机载荷' if 'V3-O3' in handle else '厂家起飞重量',
  endurance_conditions='厂家无载悬停条件；有区间时取下限',evidence_token=re.search(r'\d{4}',m).group(0))
 r['manufacturer']='iFlight'
 body=PAGES['ifair_'+handle]['body']
 if mismatch:r['source_notes'].append('起飞重量使用1400/1480mAh电池，悬停航时使用1550mAh电池；仅作条件代理测试')
 if g=='nazgul-f7':r['source_notes'].append('航时对应8000–10000mAh电池范围，重量对应10000mAh；保留该范围不确定性')
 if 'taurus' in g:
  r['props_per_axis']=2;r['motor']['count']=8;r['motor']['count_basis']='厂家八电机同轴构型'
  if g=='taurus-x8-v3':r['payload_kg']=2;r['endurance_conditions']='5.5min with 2KG load and 6S 5600mAh；AUW=2.872+2=4.872kg'
 lines=body.splitlines()
 row_esc=excerpts(body,r'^ESC:|^ESC：',1)
 r['esc_description']=row_esc[0] if row_esc else None
 for line in lines:
  if re.search(r'^(Frame\s+)?Wheelbase\s*[:：]',line,re.I):
   match=re.search(r'[:：]\s*(\d+(?:\.\d+)?)(?:\s*±\s*\d+(?:\.\d+)?)?\s*mm',line,re.I)
   if match and r['wheelbase_mm'] is None:r['wheelbase_mm']=float(match.group(1))
  if re.search(r'^Prop(?:eller)?\s*[:：]',line,re.I) and r['propeller_model'] is None:r['propeller_model']=line
  if re.search(r'^Takeoff Weight',line,re.I) and r['battery_description'] is None:r['battery_description']=line

# 9 Holybro educational/research and camera platforms.
c(91,'T-MOTOR','MN4014',330,'holybro/x650','科研开发',allup_weight_kg=3.2,empty_weight_kg=2,
 endurance_min=30,endurance_kind='hover',weight_basis='Full kit 2000g + 同页6S10000mAh电池1200g = 3200g',
 endurance_conditions='Hover with 6S10000mAh battery, no additional payload',wheelbase_mm=650,
 propeller_model='Gemfan 1555',propeller_diameter_in=15,battery_description='6S 10000mAh 1200g LiPo')
c(94,'Holybro','2216',920,'holybro/x500-v2','科研开发',endurance_min=18,endurance_kind='hover',wheelbase_mm=500,propeller_model='1045',propeller_diameter_in=10,
 source_notes=['610g处于机架规格段，非明确带电池起飞重量，故不填AUW'])
c(95,'Holybro','2216',920,'holybro/s500-v2','科研教学',endurance_min=18,endurance_kind='hover',wheelbase_mm=480,propeller_model='1045',propeller_diameter_in=10)
c(97,None,'2207',1950,'holybro/qav250','科研教学',wheelbase_mm=250,propeller_diameter_in=5,source_notes=['页面未明确电机品牌'])
c(99,None,'F1404',3800,'holybro/kopis-cine25','影视航拍',allup_weight_kg=.250,propeller_model='D63-5B',propeller_diameter_in=2.5,
 weight_basis='页面明确takeoff weight250g with4S850mAh',source_notes=['页面未明确电机品牌'])
c(100,'T-MOTOR','F90',1300,'holybro/kopis-x8-7','电影机搭载',axes=4,props_per_axis=2,propeller_model='Gemfan 7040',propeller_diameter_in=7,
 source_notes=['当前F90配置与页面航时测试2806.5电机版本不同，不拼接重量和航时作为严格测试'])
c(101,'T-MOTOR','P2207',1750,'holybro/kopis-x8-5-ducted','电影机搭载',axes=4,props_per_axis=2,propeller_model='Gemfan Hulkie5055S-3',propeller_diameter_in=5)
c(102,'T-MOTOR','P2207',1750,'holybro/kopis-x8-5-caged','电影机搭载',axes=4,props_per_axis=2,empty_weight_kg=1.2,propeller_model='Gemfan Hulkie5055S-3',propeller_diameter_in=5)
c(103,'T-MOTOR','P2207 V3.0',1750,'holybro/vision-v15','视觉导航科研',empty_weight_kg=.893,propeller_model='Gemfan6030-3',propeller_diameter_in=6,
 weight_basis='不含电池及桨，不能作为起飞重量')

# 10 Sub250 platforms, deduplicating analog/HD and RTF packages of the same model.
SUB=[(104,'1103',14000,'dollyfly16','微型高清航拍'),(105,'0702',27000,'nimble65','入门训练'),
 (106,'1304',6000,'huma20','影视航拍'),(107,'1404',4500,'oasisfly30','自由飞'),
 (108,'1404',4500,'oasisfly25','自由飞'),(113,'1002',21000,'whoopfly16','入门训练'),
 (115,'1002',21000,'nanofly20','自由飞'),(116,'M1 0803',19000,'nanofly16','自由飞')]
for i,m,k,g,u in SUB:c(i,'Sub250',m,k,'sub250/'+g,u,evidence_token=re.search(r'\d{4}',m).group(0))
subproducts=json.loads((RAW/'sub250_products.txt').read_text(encoding='utf-8'))['products']
for handle,m,k,g,u,w,t in [
 ('sub250-oasisfly35-dc-hd-o4-pro-gps-freestyle-quadcopter','1804',3450,'oasisfly35','自由飞',.245,5+20/60),
 ('dollyfly25-v2-hd-o4-pro-4s-gps-cinewhoop','1404',4500,'dollyfly25-v2','影视航拍',None,6+50/60)]:
 p=next(x for x in subproducts if x['handle']==handle)
 CANDIDATES.append(dict(source='sub250_products',handle=handle,title=p['title'],body=clean(p['body_html'])))
 c(len(CANDIDATES)-1,'Sub250',m,k,'sub250/'+g,u,allup_weight_kg=w,endurance_min=t,endurance_kind='flight_unspecified')

# 5 industrial/DSLR platforms: manufacturer configuration; not all publish flight test conditions.
add('foxair_rhea-160-hexacopter-industrial-drone-solution','T-MOTOR','U8 Lite',85,'foxtech/rhea160','测绘巡检',
 axes=6,empty_weight_kg=9,max_takeoff_weight_kg=22,propeller_model='Diamond 2995',propeller_diameter_in=29,
 battery_description='Optional 4 x Diamond6S22000mAh HV；连接方式未从页面推定',source_notes=['另有MN1005版本，未与U8版本混合'])
add('foxair_hover-3-quadcopter-industrial-drone-solution','T-MOTOR','MN6007',320,'foxtech/hover3','测绘巡检',
 empty_weight_kg=3.2,propeller_model='2255 MKII',propeller_diameter_in=22,battery_description='Diamond6S32000mAh HV')
add('foxair_gaia-160mp-heavy-lift-hexacopter-industrial-drone-solution','T-MOTOR','P80 III',100,'foxtech/gaia160mp','重载运输与消防',
 axes=6,payload_kg=30,propeller_model='3010 Carbon Fiber',propeller_diameter_in=30,
 source_notes=['网页最大载荷30kg，2023手册20kg，存在版本差异；未把手册45min与48kg拼成同一飞行条件'])
add('foxair_t810-hexacopter-artf-combo','Tarot','4114',320,'foxtech/t810','单反航拍',axes=6,
 propeller_model='CF1555MKII',propeller_diameter_in=15)
add('foxair_t960-artf-combo',None,'5008',340,'foxtech/t960','单反航拍与载荷飞行',axes=6,allup_weight_kg=6,
 endurance_min=22,endurance_kind='flight_unspecified',battery_description='6S9000mAh LiPo',
 propeller_model='1755MKII / 1855',propeller_diameter_in=17,
 weight_basis='页面test results 6KG flying weight',endurance_conditions='22min fly time with6S9000mAh and6kg；非明确hover',
 source_notes=['页面未明确电机品牌；17/18英寸选项未明确对应22min测试的具体桨'])

# Enrich selected small examples only with explicit same-page numbers.
ENRICH={
 'betafpv/aquila16':(.0725,None,'not_recorded'),
 'betafpv/cetus-x-hd':(.092,None,'not_recorded'),
 'sub250/nimble65':(.030,3.5,'flight_unspecified'),
 'sub250/nanofly16':(.038,4.75,'flight_unspecified'),
 'darwin/tinyape25-avatar':(.082,5,'flight_unspecified'),
}
for r in CASES:
 if r['platform_group'] in ENRICH:
  w,t,kind=ENRICH[r['platform_group']];r.update(allup_weight_kg=w,endurance_min=t,endurance_kind=kind,
   weight_basis='厂家同页带指定电池起飞重量')
  r['evaluation_tier']='outside_ui_weight_range'
 if r['props_per_axis']==2:
  r['motor']['count']=r['axes']*2;r['motor']['count_basis']='厂家X8八电机构型'
 elif r['axes']==6:
  r['motor']['count']=6;r['motor']['count_basis']='厂家六旋翼构型/装箱清单'
 # Do not conflate a missing flight test with a claimed zero-minute flight.
 r['missing_fields']=[k for k in ['allup_weight_kg','endurance_min'] if r[k] is None]
 if r['motor']['kv'] is None:r['missing_fields'].append('motor.kv')
 if r['motor']['brand'] is None:r['missing_fields'].append('motor.brand')
 # Recalculate after factual enrichment; do not reuse the original empty-field tier.
 if r['allup_weight_kg'] is not None and r['allup_weight_kg']<.5:
  r['evaluation_tier']='outside_ui_weight_range'
 elif r['allup_weight_kg'] is not None and r['endurance_min'] is not None:
  r['evaluation_tier']='source_hover_with_standard_environment' if r['endurance_kind']=='hover' and not r.get('condition_mismatch') else 'exploratory_flight_time_or_condition_proxy'
 else:r['evaluation_tier']='insufficient_mass_or_endurance'
 if r.get('input_weight_mode')=='payload' and r['payload_kg'] and r['endurance_min']:
  r['evaluation_tier']='exploratory_flight_time_or_condition_proxy'
 if r['source']['cache_file'].startswith('foxair_'):r['manufacturer']='Foxtech / Tarot' if r['motor']['brand']=='Tarot' else 'Foxtech'
 r['esc_description']=r.get('esc_description')

assert len(CASES)==100,len(CASES)
assert len({r['case_id'] for r in CASES})==100
assert len({(r['platform_group'],r['motor']['model'],r['motor']['kv']) for r in CASES})==100
(OUT/'cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in CASES),encoding='utf-8')
from collections import Counter
print(json.dumps(dict(cases=len(CASES),platforms=len({r['platform_group']for r in CASES}),tiers=Counter(r['evaluation_tier']for r in CASES),sources=Counter(r['source']['cache_file'].split('_products')[0] for r in CASES)),ensure_ascii=False,indent=2))
