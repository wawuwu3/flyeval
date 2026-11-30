"""Explicitly reviewed claims; quote text must exist in the saved full post."""
import json,sys,hashlib
from collections import Counter
from usage_research import OUT,ROOT,save
from unified_report import key

def main():
 records={}
 for name in ['threads.json','focused-threads.json','supplement-threads.json']:
  p=OUT/name
  if p.exists():records.update({r['id']:r for r in json.loads(p.read_text(encoding='utf8'))})
 def evidence(topic,post,quote,summary,configuration,difference,level):
  r=records[topic];p=next(p for p in r['posts']if p['number']==post)
  assert quote in p['text'],(topic,post,quote)
  source=r['source'];assert hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest()==source['sha256']
  return dict(title=r['title'],url=f"https://discuss.ardupilot.org/t/{r['slug']}/{topic}/{post}",date=p['date'][:10],quote=quote,summary=summary,configuration=configuration,difference=difference,level=level,full_post=p['text'],source=source)
 reviewed={}
 def add(brand,model,finding,items):reviewed[key(dict(brand=brand,model=model))]=dict(finding=finding,evidence=items)
 add('T-MOTOR','MN5006','同型号同 KV：有试飞及电流反馈',[
  evidence(111231,1,'A test flight was performed, and I would like assistance reviewing my logs for current draw during flight.',
   '作者更换为 MN5006 KV450 后完成试飞，报告峰值电流略高于 19A；第二条回复评价日志看起来正常。此为论坛反馈，不是独立检测报告。',
   '四旋翼；MN5006 KV450；T-Motor Air 40A；10000mAh；未在该帖明确电池串数、桨尺寸和整机重量。',
   'AI 使用 4S、15000mAh 和 17×5.8 桨；原帖电池容量不同，且缺少部分配置，不能验证 AI 整套配置或其 30.9min 航时。','reported_flight'),
  evidence(66879,1,'For the VTOL mods, I have switched the entire aircraft to 6S and I am using T-Motor MN5006 (450KV) antigravity motors.',
   'Skywalker X-8 测绘 VTOL 改装使用同型号同 KV；首帖写的是计划周末试悬停，不能把首帖当作完成试飞的证据。',
   'Skywalker X-8 VTOL；约6kg；6S；14×4.8碳桨；Air40A；升力4000mAh LiPo，前推10000mAh Li-ion。',
   '机型、重量、6S串数、14×4.8桨和双电池分工均与 AI 推荐四旋翼的4S/17×5.8/15000mAh不同。','assembled_or_planned')])
 add('SunnySky','X2814','同型号同 KV：有装机调试，另有 KV 未明实飞故障',[
  evidence(117261,1,'motors : SunnySky X2814 Brushless Motors 1000 kv',
   '2.2kg 双电机尾座式作者报告电压/输出不足，尚不能满足起飞；记录证明装机调试，没有证明成功飞行。',
   '双电机 tailsitter；X2814 KV1000；4S5000mAh；Velox45A V2；Holybro PM06；2.2kg。',
   'AI 为四旋翼、3S29000mAh、APC13×6.5、3.2kg；构型、串数、容量和重量均不同。','bench_issue'),
  evidence(89048,4,'It has 4 Sunnysky X2814 brushless motors and ZTW 40A Esc’s.',
   '四旋翼实飞翻机求助帖列出 SunnySky X2814 和4S4200mAh；该段未公开 KV，不能按 KV1000 完全匹配。',
   '4只SunnySky X2814，KV未公开；ZTW40A；4S4200mAh；Matek FC-hub；飞行中翻机。',
   '仅品牌型号相同；KV未确认，电池和飞行结果与 AI 推荐条件不同。','reported_flight_issue')])
 add('DJI','E310-2312','E310 系统有实飞；2312 装机另有调试记录',[
  evidence(15791,1,'I finished my first drone in Mid Jan and have just now been able to get a few hours on it so far.',
   'F550 作者称累计飞行数小时，主要问题是低电压报警设置；报警后又飞6.5分钟是该次剩余片段，不是总续航。',
   'F550六旋翼；DJI E310动力系统；3S5300mAh；RTFHawk2.4.5；电机KV和桨未在该帖明写。',
   'AI 是八旋翼3S3800mAh、2312 KV960和9.4×5桨；来源只到E310系统层级，不能确认整套一致。','reported_system_flight'),
  evidence(16193,1,'I kept the E310 ESCs and 2312 motors',
   '另一篇 F450 装机帖明确 E310电调+2312电机；后续通过PWM最低值调整让电机转动，没有给出完成试飞证明。',
   'F450四旋翼；E310电调、2312电机；Pixhawk替换Naza；KV、电池和桨未明确。',
   '仅系统及2312型号线索；旋翼数和任务参数未匹配，不构成 AI 配置实飞证明。','bench_issue')])
 add('T-MOTOR','MN3508','同型号同 KV、4S：有实飞电压下垂反馈',[
  evidence(42202,1,'I have a 680mm Quad frame with 2kg AUW.',
   '2kg 四旋翼作者在自动任务前飞时询问4S电池压降，电量约50%时读到14.5V，并说明电池略鼓包；属于使用问题记录。',
   '680mm四旋翼；4只MN3508 KV380；15×5.5桨；4S5200mAh；2kg；Mauch电源模块。',
   'AI 是八旋翼2.67kg、4S2800mAh、14×4.8桨；串数和电机KV相同，构型、桨、容量与重量不同。','reported_flight_issue')])
 x2216=[evidence(36921,1,'I also bought 2 of SUNNYSKY X2216 KV1100.',
   '同 KV1100 的固定翼选型帖只确认购买两只电机并咨询电调兼容性，没有飞行结果。',
   '固定翼；2只X2216 KV1100；Omnibus F4 Pro V2；拟用Turnigy Plush30A；电池、桨、航时未公开。',
   'AI 的4条方案为多旋翼3S、APC桨、8200至17000mAh；固定翼采购咨询无法证明这些多旋翼配置。','purchased_only')]
 if 68290 in records:
  x2216.append(evidence(68290,1,'I used Sunnysky X2216-8 KV: 1250 motors with APC 10x4.5 propellers.',
   'Skywalker QuadPlane 作者公开机翼和电机配置，并说明曾飞行；属于不同 KV 的 VTOL 使用线索。',
   'Skywalker QuadPlane；SunnySky X2216-8 KV1250；APC10×4.5桨；固定翼/垂直升力结构。',
   'KV1250、VTOL构型和APC10×4.5与AI的KV1100多旋翼配置不同。','other_kv_use'))
 add('SunnySky','X2216','同 KV 只查到采购；其他 KV 有 VTOL 使用线索',x2216)
 mn4004=[evidence(82378,1,'I completed assembling this copter yesterday evening and went for its first test flight today.',
   'M600机架首飞，Stabilize可飞但略晃和偏航，第二次AltHold起飞时翻机；附视频和日志链接。该段未给出KV。',
   'T-Motor M600机架；MN4004；P14×4.8桨；T-Motor四合一电调；6S2P6000mAh Li-ion；1.65kg。',
   '品牌型号相同但KV未明；AI的2.5kg/16×5.4/2400mAh和2.9kg/15×5/4400mAh均不同。','reported_flight_issue'),
  evidence(15373,1,'I’m trying the t-motor Antigravity 4004 300 KV and with a 17x5.8 T-Motor propeller.',
   '同KV300的四旋翼调试帖报告电机响应不同步、机体不稳定且无法离地，尝试多个电调仍有问题。',
   'Antigravity4004 KV300；T-Motor17×5.8桨；尝试T-Motor40A、KISS30A、DYS40A和Afro30A；串数未公开。',
   '桨和电调与AI不同；只能说明该型号需要匹配和调参，不能推断AI配置必然有相同故障。','bench_issue')]
 add('T-MOTOR','MN4004','同型号有实飞故障；同 KV 有不同桨调试问题',mn4004)
 add('T-MOTOR','Antigravity 4004','同系列同 KV：有调试和装机记录',[
  evidence(83078,1,'I setup the ESC on another 6S copter with Antigravity 4004 300KV motors and 10000mAh battery and AUW of 2kg.',
   '作者把电调移装到另一架2kg、6S、Antigravity4004 KV300无人机，仍报告无法起飞；后帖补充该机15寸桨。',
   'Antigravity4004 KV300；6S10000mAh；15寸桨；2kg；调试中无法起飞。',
   'AI为1.22kg、6S2400mAh Li-ion、14×4.8桨；仅电机型号KV和串数接近。','bench_issue')]+mn4004[1:])
 if 74772 in records:add('T-MOTOR','U8 PRO','同型号：只找到电机启动调试，KV 未明确',[
  evidence(74772,1,'so i have 4 tmotor u8 pro motors on flame 80a esc’s',
   '4只U8 PRO搭配Flame80A；一只电机在10%油门不启动，约25%才转，作者反复校准；没有实飞结果。',
   '4只U8 PRO；Flame80A；未公开KV、电池、桨和整机重量。',
   'AI为KV100、6S26000mAh、29×9.9三叶桨和6.5kg；公开信息不足以匹配。','bench_issue')])
 e2000=[evidence(63262,1,'Motor & ESC: DJI E2000 PRO',
   '8kg级飞行器作者称此前已多日试飞并进行Loiter/PosHold悬停测试，后一次Stabilize起飞翻机；该帖未明确6010型号和KV。',
   '890mm机架；DJI E2000 PRO电机电调；12S（2×6S22000mAh）；CUAV X7；题名8kg。',
   'AI为6.5kg四旋翼、12S14000mAh、21×7桨、6010 Pro KV130；只有动力系统和12S层级相近，不能确认整套一致。','reported_system_flight_issue'),
  evidence(118484,1,'I am working with DJI 6010 motors and E2000 ESCs for a hexacopter I am trying to build.',
   '另一帖明确6010电机和E2000电调用于六旋翼，去桨台架测试时两只电机启动迟缓；未证明完成试飞。',
   '六旋翼；DJI6010+E2000电调；去桨调试；KV、电池、重量未公开。',
   '型号线索相近但Pro版本、KV和AI的四旋翼任务未完整匹配。','bench_issue')]
 add('DJI','E2000-6010 Pro','E2000 PRO 系统有实飞；6010 有台架记录',e2000)
 if 119467 in records:add('T-MOTOR','U8 lite L','同系列其他 KV：有六旋翼装机记录',[
  evidence(119467,9,'30" props, U8 Lite L 95 kV motors and ALPHA 60A ESCs',
   '作者正在搭建大型六旋翼，列出U8 Lite L KV95和30寸桨，咨询推力曲线参数；这一段不证明已成功飞行。',
   '大型六旋翼；U8 Lite L KV95；30寸桨；Alpha60A；电池、重量和航时未在此段明示。',
   'AI为KV110、13S、29×9.5桨、25kg和15000mAh；KV不同且缺少核心条件。','other_kv_assembled')])
 comp=json.loads((OUT.parent/'comparison.json').read_text(encoding='utf8'));motors={key(s['candidate']['motor']):s['candidate']['motor']for r in comp['rows']for s in r['selected']}
 results=[]
 for k,m in motors.items():
  entry=reviewed.get(k,dict(finding='本轮未找到可核对的装机或实飞记录',evidence=[]))
  entry.update(motor_key=k,motor=m,search_note='已检查型号相关社区检索及现有公开资料；未获得可验证原文。商品销售页和台架参数不当作实飞证据。')
  if k==key(dict(brand='HobbyWing',model='M4006 HighProt')):entry['search_note']='检索到的 M4006 帖子是 T-Motor 品牌，已排除，不能作为 HobbyWing M4006 HighProt 的同型号使用证据。'
  results.append(entry)
 summary=dict(checked_date='2026-10-27',unique_recommended_motors=len(results),motors_with_public_evidence=sum(bool(x['evidence'])for x in results),motors_without_use_evidence=sum(not x['evidence']for x in results),full_ai_configurations_verified=0,method='公开完整原帖逐条核对；保留品牌型号/KV/构型/电压/桨/容量/重量差异；商品页不算实飞',search_limit='ArduPilot搜索接口对最后一个U12查询返回429，已停止该接口检索；其他搜索引擎本轮不可达或结果无关，不作为证据。',evidence_levels=dict(Counter(e['level']for x in results for e in x['evidence'])))
 save(OUT/'usage-evidence.json',dict(summary=summary,motors=results))
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':sys.stdout.reconfigure(encoding='utf8');main()
