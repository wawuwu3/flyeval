# 50 项任务的配置明细

原始任务见 `cases.csv`；每条完整模型响应见 `llm_only/`，FlyEval 响应见 `flyeval/`。
悬停时间为同一个正向评估器的预测值，不是实飞结果；`-` 表示未能按原配置复算。

| 案例 | 领域 / 任务 | 组别 | 电机 | 螺旋桨 | 电池 | 同模型悬停预测 |
| --- | --- | --- | --- | --- | --- | ---: |
| DB50-001 | 航拍影视 / 轻型城市短片航拍 | 已确认参数 + FlyEval | T-MOTOR MN4004 KV300 | T-MOTOR 15X5CF | lipo 6S 4500mAh | 22.1 min |
| DB50-001 | 航拍影视 / 轻型城市短片航拍 | 完整链路 | T-MOTOR MN4004 KV300 | T-MOTOR 15X5CF | lipo 6S 4500mAh | 22.1 min |
| DB50-001 | 航拍影视 / 轻型城市短片航拍 | 仅大模型 | T-Motor MN3110 KV470（未匹配库） | T-Motor P15x5 | lipo 6S 6000mAh | - |
| DB50-002 | 航拍影视 / 电影稳定镜头拍摄 | 已确认参数 + FlyEval | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.5CF | lipo 6S 12000mAh | 24.6 min |
| DB50-002 | 航拍影视 / 电影稳定镜头拍摄 | 完整链路 | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.5CF | lipo 6S 12000mAh | 24.6 min |
| DB50-002 | 航拍影视 / 电影稳定镜头拍摄 | 仅大模型 | T-Motor MN4014 KV340（未匹配库） | T-Motor P16x5.4（碳纤维，CW/CCW成对） | lipo 6S 20000mAh | - |
| DB50-003 | 航拍影视 / 山地风光航拍 | 已确认参数 + FlyEval | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.5CF | liion 6S 8000mAh | 23.7 min |
| DB50-003 | 航拍影视 / 山地风光航拍 | 完整链路 | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.5CF | liion 6S 8000mAh | 23.7 min |
| DB50-003 | 航拍影视 / 山地风光航拍 | 仅大模型 | T-Motor MN4010 KV370（未匹配库） | T-Motor 18x6.5 CF（具体子型号需核对） | liion 6S 10000mAh | - |
| DB50-004 | 航拍影视 / 大型活动高位摄影 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 12000mAh | 28.1 min |
| DB50-004 | 航拍影视 / 大型活动高位摄影 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 12000mAh | 28.1 min |
| DB50-004 | 航拍影视 / 大型活动高位摄影 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor P28x9.2 | lipo 12S 12000mAh | - |
| DB50-005 | 航拍影视 / 建筑立面精细摄影 | 已确认参数 + FlyEval | T-MOTOR U8 PRO KV100 | T-MOTOR 26X8.5CF | liion 6S 6900mAh | 29.6 min |
| DB50-005 | 航拍影视 / 建筑立面精细摄影 | 完整链路 | T-MOTOR U8 PRO KV100 | T-MOTOR 26X8.5CF | liion 6S 6900mAh | 29.6 min |
| DB50-005 | 航拍影视 / 建筑立面精细摄影 | 仅大模型 | T-Motor MN3508 KV380（未匹配库） | T-Motor MS1503 15x5.0 | liion 6S 10000mAh | - |
| DB50-006 | 电力巡检 / 配电线路近距巡检 | 已确认参数 + FlyEval | DJI E1200-4216 KV310 | DJI 17x6 | lipo 6S 11000mAh | 25.6 min |
| DB50-006 | 电力巡检 / 配电线路近距巡检 | 完整链路 | DJI E1200-4216 KV310 | DJI 17x6 | lipo 6S 11000mAh | 25.6 min |
| DB50-006 | 电力巡检 / 配电线路近距巡检 | 仅大模型 | T-Motor MN5008 KV340（未匹配库） | T-Motor P18x6.0 | lipo 6S 14000mAh | - |
| DB50-007 | 电力巡检 / 输电走廊热成像巡检 | 已确认参数 + FlyEval | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 33000mAh | 29.7 min |
| DB50-007 | 电力巡检 / 输电走廊热成像巡检 | 完整链路 | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 33000mAh | 29.7 min |
| DB50-007 | 电力巡检 / 输电走廊热成像巡检 | 仅大模型 | T-Motor U8 Lite KV85（未匹配库） | T-Motor P28×9.2 | liion 12S 15000mAh | - |
| DB50-008 | 电力巡检 / 高海拔铁塔巡检 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 11000mAh | 19.9 min |
| DB50-008 | 电力巡检 / 高海拔铁塔巡检 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 11000mAh | 19.9 min |
| DB50-008 | 电力巡检 / 高海拔铁塔巡检 | 仅大模型 | T-Motor MN701S KV170（未匹配库） | T-Motor 24x7.2 CF | lipo 12S 18000mAh | - |
| DB50-009 | 电力巡检 / 变电站设备扫描 | 已确认参数 + FlyEval | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 17000mAh | 35.1 min |
| DB50-009 | 电力巡检 / 变电站设备扫描 | 完整链路 | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 17000mAh | 35.1 min |
| DB50-009 | 电力巡检 / 变电站设备扫描 | 仅大模型 | - | - | - | - |
| DB50-010 | 电力巡检 / 山区长时间定点观测 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | liion 6S 70000mAh | 37.3 min |
| DB50-010 | 电力巡检 / 山区长时间定点观测 | 完整链路 | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | liion 6S 70000mAh | 37.3 min |
| DB50-010 | 电力巡检 / 山区长时间定点观测 | 仅大模型 | T-Motor U8II KV85（未匹配库） | T-Motor CF 28×9.2 | liion 12S 24000mAh | - |
| DB50-011 | 农业作业 / 小地块农田观察 | 已确认参数 + FlyEval | T-MOTOR U8 PRO KV100 | T-MOTOR 27X8.8CF | liion 6S 7400mAh | 25.0 min |
| DB50-011 | 农业作业 / 小地块农田观察 | 完整链路 | T-MOTOR U8 PRO KV100 | T-MOTOR 27X8.8CF | liion 6S 7400mAh | 25.0 min |
| DB50-011 | 农业作业 / 小地块农田观察 | 仅大模型 | T-Motor MN3110 KV470（未匹配库） | APC 15x5.5MR | liion 6S 12000mAh | - |
| DB50-012 | 农业作业 / 果园精准喷洒 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV150 | T-MOTOR G30X10.5CF | lipo 6S 31000mAh | 17.6 min |
| DB50-012 | 农业作业 / 果园精准喷洒 | 完整链路 | T-MOTOR U8 lite KV150 | T-MOTOR G30X10.5CF | lipo 6S 31000mAh | 17.6 min |
| DB50-012 | 农业作业 / 果园精准喷洒 | 仅大模型 | T-Motor P60 KV170（未匹配库） | T-Motor 24×7.2 CF | lipo 12S 20000mAh | - |
| DB50-013 | 农业作业 / 稻田病虫害喷洒 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV100 | T-MOTOR G28X9.2CF | lipo 13S 29000mAh | 16.2 min |
| DB50-013 | 农业作业 / 稻田病虫害喷洒 | 完整链路 | T-MOTOR U8 lite KV100 | T-MOTOR G28X9.2CF | lipo 13S 29000mAh | 16.2 min |
| DB50-013 | 农业作业 / 稻田病虫害喷洒 | 仅大模型 | T-Motor U8II KV100（未匹配库） | T-Motor 28×9.2 CF | lipo 12S 30000mAh | - |
| DB50-014 | 农业作业 / 丘陵茶园喷洒 | 已确认参数 + FlyEval | T-MOTOR U8 lite L KV95 | G29X9.5 | lipo 13S 29000mAh | 19.2 min |
| DB50-014 | 农业作业 / 丘陵茶园喷洒 | 完整链路 | T-MOTOR U8 lite L KV95 | G29X9.5 | lipo 13S 29000mAh | 19.2 min |
| DB50-014 | 农业作业 / 丘陵茶园喷洒 | 仅大模型 | Hobbywing X6 6215（未匹配库） | Hobbywing 3011（30英寸折叠桨） | lipo 12S 28000mAh | - |
| DB50-015 | 农业作业 / 农田变量施肥 | 已确认参数 + FlyEval | T-MOTOR MN801S KV120 | T-MOTOR G29X9.5 | lipo 13S 29000mAh | 14.8 min |
| DB50-015 | 农业作业 / 农田变量施肥 | 完整链路 | T-MOTOR MN801S KV120 | T-MOTOR G29X9.5 | lipo 13S 29000mAh | 14.8 min |
| DB50-015 | 农业作业 / 农田变量施肥 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor 30x10.5 CF | lipo 12S 40000mAh | - |
| DB50-016 | 物流配送 / 校园小件配送 | 已确认参数 + FlyEval | T-MOTOR U8 KV135 | T-MOTOR 29X9.5CF | lipo 6S 9500mAh | 21.9 min |
| DB50-016 | 物流配送 / 校园小件配送 | 完整链路 | T-MOTOR U8 KV135 | T-MOTOR 29X9.5CF | lipo 6S 9500mAh | 21.9 min |
| DB50-016 | 物流配送 / 校园小件配送 | 仅大模型 | T-Motor MN5008 KV340（未匹配库） | T-Motor P18x6.0（18英寸） | lipo 6S 16000mAh | - |
| DB50-017 | 物流配送 / 乡村药品配送 | 已确认参数 + FlyEval | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 30000mAh | 27.7 min |
| DB50-017 | 物流配送 / 乡村药品配送 | 完整链路 | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 30000mAh | 27.7 min |
| DB50-017 | 物流配送 / 乡村药品配送 | 仅大模型 | T-Motor P60 KV170（未匹配库） | T-Motor G22x6.6 CF | liion 12S 15000mAh | - |
| DB50-018 | 物流配送 / 山区医疗物资转运 | 已确认参数 + FlyEval | T-MOTOR MN1005 V2.0 KV90 | T-MOTOR G32X11 | lipo 13S 32000mAh | 21.2 min |
| DB50-018 | 物流配送 / 山区医疗物资转运 | 完整链路 | T-MOTOR MN1005 V2.0 KV90 | T-MOTOR G32X11 | lipo 13S 32000mAh | 21.2 min |
| DB50-018 | 物流配送 / 山区医疗物资转运 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor G28x9.2 | lipo 12S 30000mAh | - |
| DB50-019 | 物流配送 / 仓储园区短程搬运 | 已确认参数 + FlyEval | HobbyWing M8108 UL Light KV85 | ML 30X9.8 | lipo 12S 28000mAh | 18.1 min |
| DB50-019 | 物流配送 / 仓储园区短程搬运 | 完整链路 | HobbyWing M8108 UL Light KV85 | ML 30X9.8 | lipo 12S 28000mAh | 18.1 min |
| DB50-019 | 物流配送 / 仓储园区短程搬运 | 仅大模型 | T-Motor U8 Lite KV85（未匹配库） | T-Motor P30x10.5 | lipo 12S 30000mAh | - |
| DB50-020 | 物流配送 / 工地重物吊运 | 已确认参数 + FlyEval | T-MOTOR MN801S KV120 | T-MOTOR G29X9.5 | lipo 13S 37000mAh | 14.9 min |
| DB50-020 | 物流配送 / 工地重物吊运 | 完整链路 | T-MOTOR MN801S KV120 | T-MOTOR G29X9.5 | lipo 13S 37000mAh | 14.9 min |
| DB50-020 | 物流配送 / 工地重物吊运 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor 30×10.5in 碳纤维桨（具体料号未核实） | lipo 12S 33000mAh | - |
| DB50-021 | 应急救援 / 洪水灾区空中搜索 | 已确认参数 + FlyEval | T-MOTOR MN5006 KV300 | T-MOTOR P18X6.1 CF | liion 6S 16000mAh | 28.1 min |
| DB50-021 | 应急救援 / 洪水灾区空中搜索 | 完整链路 | T-MOTOR MN5006 KV300 | T-MOTOR P18X6.1 CF | liion 6S 16000mAh | 28.1 min |
| DB50-021 | 应急救援 / 洪水灾区空中搜索 | 仅大模型 | T-Motor MN4010 KV370（未匹配库） | T-Motor P18x6.0 | liion 6S 18000mAh | - |
| DB50-022 | 应急救援 / 山地热成像搜救 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 17000mAh | 26.9 min |
| DB50-022 | 应急救援 / 山地热成像搜救 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 17000mAh | 26.9 min |
| DB50-022 | 应急救援 / 山地热成像搜救 | 仅大模型 | T-Motor MN601-S KV170（未匹配库） | T-Motor NS24x7.2 | lipo 12S 20000mAh | - |
| DB50-023 | 应急救援 / 林火火场边缘侦察 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 16000mAh | 23.2 min |
| DB50-023 | 应急救援 / 林火火场边缘侦察 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 16000mAh | 23.2 min |
| DB50-023 | 应急救援 / 林火火场边缘侦察 | 仅大模型 | T-Motor U8 Lite KV85（未匹配库） | T-Motor P28x9.2（28x9.2 CF） | lipo 12S 16000mAh | - |
| DB50-024 | 应急救援 / 应急通信设备投送 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | lipo 6S 55000mAh | 19.8 min |
| DB50-024 | 应急救援 / 应急通信设备投送 | 完整链路 | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | lipo 6S 55000mAh | 19.8 min |
| DB50-024 | 应急救援 / 应急通信设备投送 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor P28×9.2 CF | lipo 12S 30000mAh | - |
| DB50-025 | 应急救援 / 夜间失踪人员定位 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 11000mAh | 35.1 min |
| DB50-025 | 应急救援 / 夜间失踪人员定位 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 11000mAh | 35.1 min |
| DB50-025 | 应急救援 / 夜间失踪人员定位 | 仅大模型 | T-Motor MN5008 KV340（未匹配库） | T-Motor P18x6.0 CF | liion 6S 30000mAh | - |
| DB50-026 | 测绘勘探 / 建筑工地地形测绘 | 已确认参数 + FlyEval | T-MOTOR U8 KV135 | T-MOTOR 29X9.5CF | liion 6S 11000mAh | 28.6 min |
| DB50-026 | 测绘勘探 / 建筑工地地形测绘 | 完整链路 | T-MOTOR U8 KV135 | T-MOTOR 29X9.5CF | liion 6S 11000mAh | 28.6 min |
| DB50-026 | 测绘勘探 / 建筑工地地形测绘 | 仅大模型 | T-Motor MN4114 KV340（未匹配库） | P18x6.1 | liion 6S 15000mAh | - |
| DB50-027 | 测绘勘探 / 矿区三维建模 | 已确认参数 + FlyEval | T-MOTOR U8 lite L KV95 | G29X9.5 | liion 13S 31000mAh | 30.2 min |
| DB50-027 | 测绘勘探 / 矿区三维建模 | 完整链路 | T-MOTOR U8 lite L KV95 | G29X9.5 | liion 13S 31000mAh | 30.2 min |
| DB50-027 | 测绘勘探 / 矿区三维建模 | 仅大模型 | T-Motor MN701S KV100（未匹配库） | T-Motor P24x7.2 | liion 12S 30000mAh | - |
| DB50-028 | 测绘勘探 / 森林激光雷达测绘 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 22000mAh | 33.9 min |
| DB50-028 | 测绘勘探 / 森林激光雷达测绘 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 22000mAh | 33.9 min |
| DB50-028 | 测绘勘探 / 森林激光雷达测绘 | 仅大模型 | T-Motor U8 Lite KV130（未匹配库） | T-Motor P24×7.2 | liion 12S 30000mAh | - |
| DB50-029 | 测绘勘探 / 考古遗址正射摄影 | 已确认参数 + FlyEval | SunnySky M8 KV100 | 29X9.5 | liion 6S 8800mAh | 29.8 min |
| DB50-029 | 测绘勘探 / 考古遗址正射摄影 | 完整链路 | SunnySky M8 KV100 | 29X9.5 | liion 6S 8800mAh | 29.8 min |
| DB50-029 | 测绘勘探 / 考古遗址正射摄影 | 仅大模型 | T-Motor MN4014 KV330（未匹配库） | T-Motor P16x5.4 | liion 6S 10000mAh | - |
| DB50-030 | 测绘勘探 / 山谷地质样本勘查 | 已确认参数 + FlyEval | T-MOTOR U8 lite L KV110 | G29X9.5 | lipo 13S 53000mAh | 23.3 min |
| DB50-030 | 测绘勘探 / 山谷地质样本勘查 | 完整链路 | T-MOTOR U8 lite L KV110 | G29X9.5 | lipo 13S 53000mAh | 23.3 min |
| DB50-030 | 测绘勘探 / 山谷地质样本勘查 | 仅大模型 | T-Motor MN701-S KV135（未匹配库） | T-Motor P24x7.9 (CF) | lipo 12S 40000mAh | - |
| DB50-031 | 生态环境 / 城市空气质量采样 | 已确认参数 + FlyEval | T-MOTOR MN4006 KV380 | T-MOTOR 15X5CF | liion 6S 11000mAh | 35.1 min |
| DB50-031 | 生态环境 / 城市空气质量采样 | 完整链路 | T-MOTOR MN4006 KV380 | T-MOTOR 15X5CF | liion 6S 11000mAh | 35.1 min |
| DB50-031 | 生态环境 / 城市空气质量采样 | 仅大模型 | T-Motor MN4014 KV330（未匹配库） | T-Motor P18x5.5 | liion 6S 10000mAh | - |
| DB50-032 | 生态环境 / 湖泊水质取样 | 已确认参数 + FlyEval | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | lipo 6S 29000mAh | 20.0 min |
| DB50-032 | 生态环境 / 湖泊水质取样 | 完整链路 | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | lipo 6S 29000mAh | 20.0 min |
| DB50-032 | 生态环境 / 湖泊水质取样 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor 28×9.2 CF | lipo 12S 22000mAh | - |
| DB50-033 | 生态环境 / 野生动物远距观察 | 已确认参数 + FlyEval | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 24000mAh | 36.3 min |
| DB50-033 | 生态环境 / 野生动物远距观察 | 完整链路 | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 24000mAh | 36.3 min |
| DB50-033 | 生态环境 / 野生动物远距观察 | 仅大模型 | T-Motor MN5212 KV340（未匹配库） | T-Motor P18x6.1 CF | liion 6S 29400mAh | - |
| DB50-034 | 生态环境 / 海岸湿地植被监测 | 已确认参数 + FlyEval | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 30000mAh | 34.1 min |
| DB50-034 | 生态环境 / 海岸湿地植被监测 | 完整链路 | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | liion 6S 30000mAh | 34.1 min |
| DB50-034 | 生态环境 / 海岸湿地植被监测 | 仅大模型 | T-Motor U8 Lite KV100（未匹配库） | T-Motor P28x9.2 CF | liion 12S 12000mAh | - |
| DB50-035 | 生态环境 / 高原冰川气象测量 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | lipo 6S 40000mAh | 21.8 min |
| DB50-035 | 生态环境 / 高原冰川气象测量 | 完整链路 | T-MOTOR U8 lite KV190 | T-MOTOR G29X9.5CF | lipo 6S 40000mAh | 21.8 min |
| DB50-035 | 生态环境 / 高原冰川气象测量 | 仅大模型 | T-Motor U8 Lite KV170（未匹配库） | T-Motor G24x8.0 | lipo 12S 12000mAh | - |
| DB50-036 | 公共安全 / 城市道路交通观察 | 已确认参数 + FlyEval | T-MOTOR U8 KV135 | T-MOTOR 27X8.8CF | liion 6S 11000mAh | 31.3 min |
| DB50-036 | 公共安全 / 城市道路交通观察 | 完整链路 | T-MOTOR U8 KV135 | T-MOTOR 27X8.8CF | liion 6S 11000mAh | 31.3 min |
| DB50-036 | 公共安全 / 城市道路交通观察 | 仅大模型 | T-Motor MN3110 KV470（未匹配库） | T-Motor P18x6.1 | liion 6S 14000mAh | - |
| DB50-037 | 公共安全 / 大型活动上空观察 | 已确认参数 + FlyEval | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 25000mAh | 34.9 min |
| DB50-037 | 公共安全 / 大型活动上空观察 | 完整链路 | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 25000mAh | 34.9 min |
| DB50-037 | 公共安全 / 大型活动上空观察 | 仅大模型 | T-Motor MN5008 KV340（未匹配库） | T-Motor P18×6.1 | liion 6S 35000mAh | - |
| DB50-038 | 公共安全 / 森林防火日常巡逻 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 24000mAh | 41.5 min |
| DB50-038 | 公共安全 / 森林防火日常巡逻 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 24000mAh | 41.5 min |
| DB50-038 | 公共安全 / 森林防火日常巡逻 | 仅大模型 | T-Motor MN601-S KV170（未匹配库） | T-Motor 24x7.2 CF | liion 12S 25000mAh | - |
| DB50-039 | 公共安全 / 园区夜间安防巡逻 | 已确认参数 + FlyEval | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 16000mAh | 38.0 min |
| DB50-039 | 公共安全 / 园区夜间安防巡逻 | 完整链路 | DJI E1200-4216 KV310 | DJI 17x6 | liion 6S 16000mAh | 38.0 min |
| DB50-039 | 公共安全 / 园区夜间安防巡逻 | 仅大模型 | T-Motor MN4014 KV400（未匹配库） | T-Motor P16x5.4 | liion 6S 30000mAh | - |
| DB50-040 | 公共安全 / 港区设施安全巡查 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV85 | T-MOTOR G29X9.5CF | lipo 13S 33000mAh | 30.3 min |
| DB50-040 | 公共安全 / 港区设施安全巡查 | 完整链路 | T-MOTOR U8 lite KV85 | T-MOTOR G29X9.5CF | lipo 13S 33000mAh | 30.3 min |
| DB50-040 | 公共安全 / 港区设施安全巡查 | 仅大模型 | T-Motor U8 Lite KV85（未匹配库） | T-Motor P28x9.2 CF | lipo 12S 33000mAh | - |
| DB50-041 | 工业维护 / 桥梁底部结构检查 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 11000mAh | 24.7 min |
| DB50-041 | 工业维护 / 桥梁底部结构检查 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | lipo 12S 11000mAh | 24.7 min |
| DB50-041 | 工业维护 / 桥梁底部结构检查 | 仅大模型 | T-Motor MN5212 KV340（未匹配库） | T-Motor P18x6.0 碳纤维桨（18英寸，6.0英寸螺距） | lipo 6S 25000mAh | - |
| DB50-042 | 工业维护 / 高烟囱外壁检测 | 已确认参数 + FlyEval | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.9CF(3PCS) | lipo 6S 12000mAh | 24.0 min |
| DB50-042 | 工业维护 / 高烟囱外壁检测 | 完整链路 | T-MOTOR U8 PRO KV100 | T-MOTOR 29X9.9CF(3PCS) | lipo 6S 12000mAh | 24.0 min |
| DB50-042 | 工业维护 / 高烟囱外壁检测 | 仅大模型 | T-Motor MN5212 KV340（未匹配库） | T-Motor P20x6.0 | lipo 6S 20000mAh | - |
| DB50-043 | 工业维护 / 光伏电站热斑巡检 | 已确认参数 + FlyEval | HobbyWing M4006 HighProt KV330 | MP 17X5.8 | liion 6S 19000mAh | 37.7 min |
| DB50-043 | 工业维护 / 光伏电站热斑巡检 | 完整链路 | HobbyWing M4006 HighProt KV330 | MP 17X5.8 | liion 6S 19000mAh | 37.7 min |
| DB50-043 | 工业维护 / 光伏电站热斑巡检 | 仅大模型 | T-Motor MN4014 KV330（未匹配库） | T-Motor P16x5.4（CW/CCW 成对） | liion 6S 18000mAh | - |
| DB50-044 | 工业维护 / 油气管线阀站检查 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 25000mAh | 35.3 min |
| DB50-044 | 工业维护 / 油气管线阀站检查 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 25000mAh | 35.3 min |
| DB50-044 | 工业维护 / 油气管线阀站检查 | 仅大模型 | T-Motor P80-X KV120（未匹配库） | T-Motor 24x7.2 CF | liion 12S 18000mAh | - |
| DB50-045 | 工业维护 / 近海平台设备巡检 | 已确认参数 + FlyEval | T-MOTOR U8 lite L KV95 | G29X9.5 | lipo 13S 38000mAh | 25.3 min |
| DB50-045 | 工业维护 / 近海平台设备巡检 | 完整链路 | T-MOTOR U8 lite L KV95 | G29X9.5 | lipo 13S 38000mAh | 25.3 min |
| DB50-045 | 工业维护 / 近海平台设备巡检 | 仅大模型 | T-Motor U8II Lite KV150（未匹配库） | T-Motor G28×9.2 | lipo 12S 35000mAh | - |
| DB50-046 | 科研教育 / 实验室动力学试验平台 | 已确认参数 + FlyEval | T-MOTOR MN4004 KV400 | T-MOTOR 14X4.8CF | lipo 6S 5500mAh | 20.0 min |
| DB50-046 | 科研教育 / 实验室动力学试验平台 | 完整链路 | T-MOTOR MN4004 KV400 | T-MOTOR 14X4.8CF | lipo 6S 5500mAh | 20.0 min |
| DB50-046 | 科研教育 / 实验室动力学试验平台 | 仅大模型 | T-Motor MN3508 KV380（未匹配库） | APC 15x5.5MR | lipo 6S 8000mAh | - |
| DB50-047 | 科研教育 / 大气传感器低空测量 | 已确认参数 + FlyEval | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 14000mAh | 32.0 min |
| DB50-047 | 科研教育 / 大气传感器低空测量 | 完整链路 | DJI E2000-6010 Pro KV130 | DJI 21x7 | liion 12S 14000mAh | 32.0 min |
| DB50-047 | 科研教育 / 大气传感器低空测量 | 仅大模型 | T-Motor MN501-S KV300（未匹配库） | T-Motor P22x7.2 | liion 6S 21000mAh | - |
| DB50-048 | 科研教育 / 视觉导航算法试验 | 已确认参数 + FlyEval | SunnySky M8 KV100 | 29X9.5 | lipo 6S 8900mAh | 26.9 min |
| DB50-048 | 科研教育 / 视觉导航算法试验 | 完整链路 | SunnySky M8 KV100 | 29X9.5 | lipo 6S 8900mAh | 26.9 min |
| DB50-048 | 科研教育 / 视觉导航算法试验 | 仅大模型 | T-Motor MN4014 KV400（未匹配库） | T-Motor P18x6.1CF | lipo 6S 12000mAh | - |
| DB50-049 | 科研教育 / 多传感器融合载荷试验 | 已确认参数 + FlyEval | T-MOTOR U8 lite KV190 | T-MOTOR G28X9.2CF | lipo 6S 47000mAh | 23.3 min |
| DB50-049 | 科研教育 / 多传感器融合载荷试验 | 完整链路 | T-MOTOR U8 lite KV190 | T-MOTOR G28X9.2CF | lipo 6S 47000mAh | 23.3 min |
| DB50-049 | 科研教育 / 多传感器融合载荷试验 | 仅大模型 | T-Motor U8 Lite KV150（未匹配库） | T-Motor P28x9.2 CF | lipo 12S 22000mAh | - |
| DB50-050 | 科研教育 / 长时悬停环境观测试验 | 已确认参数 + FlyEval | T-MOTOR U8 lite L KV95 | G29X9.5 | liion 13S 63000mAh | 44.4 min |
| DB50-050 | 科研教育 / 长时悬停环境观测试验 | 完整链路 | T-MOTOR U8 lite L KV95 | G29X9.5 | liion 13S 63000mAh | 44.4 min |
| DB50-050 | 科研教育 / 长时悬停环境观测试验 | 仅大模型 | T-Motor U8II KV100（未匹配库） | T-Motor P30x10.5 CF | liion 12S 60000mAh | - |
