# 同一大模型、同一数据库的动力选型对比实验

模型：`deepseek-v4-flash`；温度 0.1；本次完成 50/50 条任务，每条任务一次选择，比较首选配置。

本报告记录真实 API 调用和软件性能复算。任务为合成任务；不代表专家认可、台架或飞行达标。

## 对照设置

- A（FlyEval）：同一大模型按现有生产提示词解析任务，共享解析结果 → 当前 V2 默认算法 → Top-1。
- B（同库大模型）：完全相同的共享解析结果及原始明确需求 → 同一大模型读取全部 2,235 条候选及电池/价格资料 → 返回精确候选 ID、容量和机架尺寸。
- 两组的电机、桨、电压和电调均绑定数据库组合；电池容量和机架尺寸是设计参数，没有伪称存在电池商品库。
- B 未获得 V2 候选、评分或评估器反馈；没有外部计算工具。A 内部使用工程计算和排序，这是实验自变量。
- 两组均在选定方案之后调用同一个未修改的 EnduranceEval，使用原始任务总重、海拔和电池要求。
- 全量数据库原始值、候选 ID 映射、提示词、每次模型响应/用量及完整复算请求/响应均已保存。
- 当前本地曲线表状态：`{'uavprop_curve_lookup': None, 'uavprop_curve_point': None}`；V2可用曲线键 0。未使用另一个有更多数据的远程库。

## 结果

|指标|A：FlyEval|B：同库大模型|
|---|---:|---:|
|返回配置|49/50|49/50|
|统一评估器可计算|49/50|49/50|
|预测悬停达到目标|20/50|1/50|
|预测严格达标|15/50|0/50|
|有安全告警|10/50|19/50|
|预留16%机架质量后仍满足质量预算|49/50|49/50|
|严格达标且通过机架质量预留检查|15/50|0/50|

严格达标定义：请求电池类型一致、前向计算成功、界面显示的悬停时长不低于目标、无 safety_warnings。时长采用评估器界面的一位小数；原始更高精度值也保存在记录中。额外质量检查是补充指标，并非原评估器的全部安全性证明。

共享解析：有效 49/50，核心字段与原始任务全部一致 49/50。

配对结果：双方达标 0，仅 FlyEval 达标 15，仅大模型达标 0，双方未达标 35。

严格达标差值：+30.0 个百分点；精确双侧 McNemar p=6.104e-05（仅描述当前固定50条合成任务的配对结果）。

选型步骤耗时中位数（不含共享解析和后验复算）：A 2.67s；B 66.03s。B包含传输完整候选上下文的成本，A为本地算法时间。

## 逐领域结果

|领域|任务数|FlyEval严格达标|同库大模型严格达标|
|---|---:|---:|---:|
|航拍影视|5|2|0|
|电力巡检|5|2|0|
|农业作业|5|1|0|
|物流配送|5|0|0|
|应急救援|5|2|0|
|测绘勘探|5|1|0|
|生态环境|5|1|0|
|公共安全|5|3|0|
|工业维护|5|1|0|
|科研教育|5|2|0|

## 解释边界与论文用法

这项对照回答：在固定候选信息和共享需求理解后，工程选型算法与同一LLM直接选型的首选方案，在同一个性能模型下有何差别。它不单独证明大模型比人工差，也不证明真实飞行性能。

一次采样不足以估计LLM随机波动；温度0.1仍可能产生差异。模型别名相同不保证服务端权重永远固定，响应返回的模型标识、指纹和请求ID已保留。

任务已包含清楚的数值要求，没有研究多轮澄清；未建立每条任务的可行解真值，因此未达标不能自动归因于推理错误或任务物理不可行。

A和后验评估器共享工程假设，存在模型同源优势。应进一步增加独立性能模型、专家盲评、台架或实飞验证；不能把本结果写为实际安全保证。

此轮没有预算约束，价格只作已知属性保留，不据此声称验证了成本优化。需要成本贡献时应新增带预算、同样条件的独立任务。

## 逐条配置

完整参数见 configuration_comparison.csv，每个任务各两行；下表保留电机、桨、电池容量、复算时长和严格达标。

|任务|目标min|A：FlyEval配置|A复算min /达标|B：同库LLM配置|B复算min /达标|
|---|---:|---|---|---|---|
|DB50-001|22|T-MOTOR MN4004 KV300 / T-MOTOR 15X5CF / 6S 4500mAh|22.1 / 是|EMAX MT2216-810KV / 1055 Carbon Fiber / 3S 11400mAh|16.6 / 否|
|DB50-002|24|T-MOTOR U8 PRO KV100 / T-MOTOR 29X9.5CF / 6S 12000mAh|24.6 / 否|T-MOTOR MN4012 KV340 / T-MOTOR 16X5.4 / 6S 18000mAh|18.9 / 否|
|DB50-003|25|T-MOTOR U8 PRO KV100 / T-MOTOR 29X9.5CF / 6S 8000mAh|23.7 / 否|T-MOTOR MN5006 KV300 / T-MOTOR P18X6.1 CF / 6S 12000mAh|20.2 / 否|
|DB50-004|28|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 12000mAh|28.1 / 是|T-MOTOR MN4112 KV320 / P17X5.8 / 6S 33000mAh|23 / 否|
|DB50-005|30|T-MOTOR U8 PRO KV100 / T-MOTOR 26X8.5CF / 6S 6900mAh|29.6 / 否|T-MOTOR MN3508 KV380 / T-MOTOR 15X5CF / 6S 9500mAh|20.9 / 否|
|DB50-006|25|DJI E1200-4216 KV310 / DJI 17x6 / 6S 11000mAh|25.6 / 是|T-MOTOR MN4014 KV330 / T-MOTOR 17X5.8CF / 6S 16000mAh|22 / 否|
|DB50-007|30|T-MOTOR U8 KV170 / T-MOTOR 29X9.5CF / 6S 33000mAh|29.7 / 否|JFRC U90+ KV80 / JF 28x9 / 12S 12500mAh|26.2 / 否|
|DB50-008|22|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 11000mAh|19.9 / 否|T-MOTOR MN4014 KV330 / T-MOTOR 17X5.8CF / 6S 32000mAh|15.5 / 否|
|DB50-009|35|DJI E1200-4216 KV310 / DJI 17x6 / 6S 17000mAh|35.1 / 是|Daulsky XM7010HD KV350 / Carbon 18x6 / 6S 26000mAh|31.2 / 否|
|DB50-010|40|T-MOTOR U8 lite KV190 / T-MOTOR G29X9.5CF / 6S 70000mAh|37.3 / 否|HobbyWing M8108 UL Light KV150 / GP 29X9.5 / 6S 56000mAh|32 / 否|
|DB50-011|25|T-MOTOR U8 PRO KV100 / T-MOTOR 27X8.8CF / 6S 7400mAh|25 / 否|HobbyWing M4006 HighProt KV330 / MP 17X5.8 / 6S 10000mAh|19.9 / 否|
|DB50-012|18|T-MOTOR U8 lite KV150 / T-MOTOR G30X10.5CF / 6S 31000mAh|17.6 / 否|HLY Q6L KV330 / Carbon 22x5.5 / 6S 37200mAh|14.3 / 否|
|DB50-013|16|T-MOTOR U8 lite KV100 / T-MOTOR G28X9.2CF / 13S 29000mAh|16.2 / 是|Xoar TA8015 KV100 / Xoar PJP-T-L 29X9.5 / 13S 19000mAh|14.1 / 否|
|DB50-014|20|T-MOTOR U8 lite L KV95 / G29X9.5 / 13S 29000mAh|19.2 / 否|T-MOTOR P60 KV170 / T-MOTOR 22X6.6CF / 13S 30000mAh|15.5 / 否|
|DB50-015|15|T-MOTOR MN801S KV120 / T-MOTOR G29X9.5 / 13S 29000mAh|14.8 / 否|Xoar TA8015 KV100 / Xoar PJP-T-L 29X9.5 / 13S 23000mAh|11.3 / 否|
|DB50-016|22|T-MOTOR U8 KV135 / T-MOTOR 29X9.5CF / 6S 9500mAh|21.9 / 否|T-MOTOR U10 KV100 / T-MOTOR 30X10.5CF / 11S 3300mAh|18 / 否|
|DB50-017|28|T-MOTOR U8 KV170 / T-MOTOR 29X9.5CF / 6S 30000mAh|27.7 / 否|HobbyWing M8108 UL Light KV150 / GP 28X9.2 / 6S 23000mAh|22.3 / 否|
|DB50-018|23|T-MOTOR MN1005 V2.0 KV90 / T-MOTOR G32X11 / 13S 32000mAh|21.2 / 否|HobbyWing M8108 UL Light KV85 / ML 30X9.8 / 12S 30000mAh|19.4 / 否|
|DB50-019|18|HobbyWing M8108 UL Light KV85 / ML 30X9.8 / 12S 28000mAh|18.1 / 否|T-MOTOR MN1005 V2.0 KV90 / T-MOTOR G32X11 / 13S 21000mAh|14 / 否|
|DB50-020|15|T-MOTOR MN801S KV120 / T-MOTOR G29X9.5 / 13S 37000mAh|14.9 / 否|Daulsky XM9015HD KV120 / Carbon 26x8 / 12S 48000mAh|11.9 / 否|
|DB50-021|28|T-MOTOR MN5006 KV300 / T-MOTOR P18X6.1 CF / 6S 16000mAh|28.1 / 是|T-MOTOR U8 PRO KV100 / T-MOTOR 29X9.5CF / 6S 7500mAh|23.1 / 否|
|DB50-022|30|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 17000mAh|26.9 / 否|T-MOTOR U8 PRO KV100 / T-MOTOR 30X10.5CF / 6S 24000mAh|21.2 / 否|
|DB50-023|24|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 16000mAh|23.2 / 否|HobbyWing M6210 HP KV320 / MP 22X7.8 / 6S 32000mAh|18.9 / 否|
|DB50-024|20|T-MOTOR U8 lite KV190 / T-MOTOR G29X9.5CF / 6S 55000mAh|19.8 / 否|SunnySky X8318S KV100 / 30X10.5 / 12S 22000mAh|15.9 / 否|
|DB50-025|35|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 11000mAh|35.1 / 是|HobbyWing M8108 UL Light KV150 / GP 29X9.5 / 6S 16000mAh|26.6 / 否|
|DB50-026|28|T-MOTOR U8 KV135 / T-MOTOR 29X9.5CF / 6S 11000mAh|28.6 / 是|T-MOTOR U8 PRO KV100 / T-MOTOR 29X9.5CF / 6S 9000mAh|24.5 / 否|
|DB50-027|32|T-MOTOR U8 lite L KV95 / G29X9.5 / 13S 31000mAh|30.2 / 否|HobbyWing M8108 UL Light KV100 / GP 29X9.5 / 12S 28000mAh|28.9 / 否|
|DB50-028|35|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 22000mAh|33.9 / 否|HobbyWing M8108 UL Light KV150 / GP 29X9.5 / 6S 33500mAh|28.2 / 否|
|DB50-029|30|SunnySky M8 KV100 / 29X9.5 / 6S 8800mAh|29.8 / 否|HobbyWing M8108 UL Light KV150 / GP 28X9.2 / 6S 7500mAh|27.9 / 否|
|DB50-030|25|T-MOTOR U8 lite L KV110 / G29X9.5 / 13S 53000mAh|23.3 / 否|Xoar TA8015 KV100 / Xoar PJP-T-L 29X9.5 / 13S 32000mAh|19.2 / 否|
|DB50-031|35|—  /  / S mAh|— / 否|—  /  / S mAh|— / 否|
|DB50-032|20|T-MOTOR U8 KV170 / T-MOTOR 29X9.5CF / 6S 29000mAh|20 / 否|HobbyWing M8108 UL Light KV150 / GP 28X9.2 / 6S 22500mAh|16.3 / 否|
|DB50-033|38|DJI E1200-4216 KV310 / DJI 17x6 / 6S 24000mAh|36.3 / 否|T-MOTOR MN4116 KV340 / P18X6.1 / 6S 30000mAh|30.6 / 否|
|DB50-034|34|T-MOTOR U8 KV170 / T-MOTOR 29X9.5CF / 6S 30000mAh|34.1 / 是|HobbyWing M8108 UL Light KV150 / GP 28X9.2 / 6S 24000mAh|28.7 / 否|
|DB50-035|24|T-MOTOR U8 lite KV190 / T-MOTOR G29X9.5CF / 6S 40000mAh|21.8 / 否|SunnySky M8 KV100 / 28X9.2 / 12S 17500mAh|16.7 / 否|
|DB50-036|30|T-MOTOR U8 KV135 / T-MOTOR 27X8.8CF / 6S 11000mAh|31.3 / 是|HobbyWing M5208 HighProt KV320 / MP 21X6.3 / 6S 11200mAh|23.8 / 否|
|DB50-037|35|DJI E1200-4216 KV310 / DJI 17x6 / 6S 25000mAh|34.9 / 否|T-MOTOR U8 KV135 / T-MOTOR 29X9.5CF / 6S 18350mAh|28 / 否|
|DB50-038|42|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 24000mAh|41.5 / 否|SunnySky M8 KV100 / 28X9.2 / 8S 30000mAh|32.1 / 否|
|DB50-039|38|DJI E1200-4216 KV310 / DJI 17x6 / 6S 16000mAh|38 / 是|T-MOTOR U8 PRO KV135 / T-MOTOR 26X8.5CF / 6S 11350mAh|27.8 / 否|
|DB50-040|30|T-MOTOR U8 lite KV85 / T-MOTOR G29X9.5CF / 13S 33000mAh|30.3 / 是|HobbyWing M8108 UL Light KV85 / ML 30X9.8 / 12S 28000mAh|25.3 / 否|
|DB50-041|25|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 11000mAh|24.7 / 否|T-MOTOR U7 V2.0 KV280 / T-MOTOR 18*6.1CF / 6S 26000mAh|18.6 / 否|
|DB50-042|24|T-MOTOR U8 PRO KV100 / T-MOTOR 29X9.9CF(3PCS) / 6S 12000mAh|24 / 否|HLY W60-35B KV250 / Carbon 22x5.5 / 6S 13200mAh|19.2 / 否|
|DB50-043|38|HobbyWing M4006 HighProt KV330 / MP 17X5.8 / 6S 19000mAh|37.7 / 否|T-MOTOR U8 PRO KV135 / T-MOTOR 29X9.5CF / 6S 8800mAh|31.6 / 否|
|DB50-044|36|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 25000mAh|35.3 / 否|HLY W60-35B KV250 / Carbon 22x5.5 / 6S 73300mAh|41.5 / 否|
|DB50-045|25|T-MOTOR U8 lite L KV95 / G29X9.5 / 13S 38000mAh|25.3 / 是|SunnySky M8 KV135 / 28X9.2 / 9S 44000mAh|19.7 / 否|
|DB50-046|20|T-MOTOR MN4004 KV400 / T-MOTOR 14X4.8CF / 6S 5500mAh|20 / 是|T-MOTOR MN4014 KV330 / T-MOTOR 15X5CF / 6S 4500mAh|17.2 / 否|
|DB50-047|32|DJI E2000-6010 Pro KV130 / DJI 21x7 / 12S 14000mAh|32 / 是|T-MOTOR U8 PRO KV100 / T-MOTOR 28X9.2CF / 6S 21000mAh|24.9 / 否|
|DB50-048|27|SunnySky M8 KV100 / 29X9.5 / 6S 8900mAh|26.9 / 否|T-MOTOR U8 PRO KV135 / T-MOTOR 29X9.5CF / 6S 7000mAh|24.4 / 否|
|DB50-049|24|T-MOTOR U8 lite KV190 / T-MOTOR G28X9.2CF / 6S 47000mAh|23.3 / 否|T-MOTOR U8 PRO KV170 / T-MOTOR 29X9.5CF / 6S 40000mAh|19.9 / 否|
|DB50-050|45|T-MOTOR U8 lite L KV95 / G29X9.5 / 13S 63000mAh|44.4 / 否|JFRC U90+ KV80 / JF 28x9 / 12S 45000mAh|40.1 / 否|

质量预算统计已按评估器字段的实际含义复核：power_mass_kg 已包含电池，剩余质量=总重−power_mass_kg。初始重复扣除电池的辅助统计已统一修正，原值和修正明细保留于记录和 mass_metric_correction.json；主要达标率及所有配置、模型回答、原始复算结果均未改变。
