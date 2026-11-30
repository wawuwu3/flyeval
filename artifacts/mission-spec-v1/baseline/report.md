# 需求规范评测运行报告

对象：legacy_local_parser_plus_v1_policy_adapter

本报告只衡量需求理解与规范适配。用例均为待专家审核的合成初稿；没有测试动力求解、价格完整性或仿真任务完成。

本地解析器基线中的来源、口径及决策包含新增适配层的处理，不能当作原页面AI助手的独立成绩。test划分已用于本轮检查，不是正式盲测集。

| 指标 | 结果 |
|---|---|
| 用例数 | 60 |
| 规范合法 | 60 |
| 字段值准确率 | 85.96%（306/356） |
| 来源及确认状态准确率 | 84.83% |
| 严格通过率 | 50.00%（30/60） |
| 决策准确率 | 91.67% |
| 缺失项召回率 | 95.38% |
| 未支持约束召回率 | 40.00% |
| 冲突召回率 | 0.00% |
| 无依据已知事实数 | 13 |

| 层次 | 数量 | 字段值准确率 | 严格通过率 |
|---|---|---|---|
| L0 | 8 | 100.00% | 62.50% |
| L1 | 31 | 85.57% | 51.61% |
| L2 | 8 | 97.50% | 75.00% |
| L3 | 13 | 80.12% | 23.08% |

## 未通过用例

| ID | 字段差异 | 来源/确认差异 | 决策（预期 → 输出） |
|---|---|---|---|
| photo_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 1200 → None; budget_scope: motor_set → None | - | clarify → clarify |
| inspection_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 1700 → None; budget_scope: motor_set → None | - | clarify → clarify |
| agriculture_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 2200 → None; budget_scope: motor_set → None | - | clarify → clarify |
| delivery_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 2700 → None; budget_scope: motor_set → None | - | clarify → clarify |
| high_altitude_L0 | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | clarify → clarify |
| high_altitude_L1 | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | clarify → clarify |
| high_altitude_L2 | altitude_asl_m: 3000 → 8 | - | ready → ready |
| high_altitude_L3 | altitude_asl_m: 3000 → 8; data_source: measured → all; battery_cells: 6 → None; budget_cny: 3200 → None; budget_scope: motor_set → None | - | clarify → clarify |
| long_hover_L0 | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | clarify → clarify |
| long_hover_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 3700 → None; budget_scope: motor_set → None | - | clarify → clarify |
| heavy_L0 | 值相同；另查缺失项、未支持约束、冲突或额外事实 | purpose | clarify → clarify |
| heavy_L3 | data_source: measured → all; battery_cells: 6 → None; budget_cny: 4200 → None; budget_scope: motor_set → None | - | clarify → clarify |
| coaxial_L1 | mass_basis: frame_payload → payload | - | clarify → clarify |
| coaxial_L2 | mass_basis: frame_payload → payload | - | ready → ready |
| coaxial_L3 | mass_basis: frame_payload → payload; data_source: measured → all; battery_cells: 6 → None; budget_cny: 4700 → None; budget_scope: motor_set → None | - | clarify → clarify |
| mass_ambiguous | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | clarify → clarify |
| mass_conflict | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | conflict → clarify |
| mass_negative | 值相同；另查缺失项、未支持约束、冲突或额外事实 | - | conflict → clarify |
| duration_hours | target_endurance_min: 45 → 0.75 | - | clarify → clarify |
| duration_seconds | target_endurance_min: 45 → 2700 | - | clarify → clarify |
| duration_mission | endurance_basis: mission → unspecified | - | clarify → clarify |
| budget_aircraft | budget_cny: 8000 → None; budget_scope: aircraft → None | - | clarify → clarify |
| budget_ambiguous | budget_cny: 8000 → None; budget_scope: unspecified → None | - | clarify → clarify |
| battery_cells | battery_cells: 8 → None | - | clarify → clarify |
| budget_negative | budget_scope: motor_set → None | - | conflict → clarify |
| fixed_wing | airframe: fixed_wing → 6:1 | - | out_of_scope → clarify |
| update_duration | 值相同；另查缺失项、未支持约束、冲突或额外事实 | purpose | ready → ready |
| negated_airframe | airframe: 4:1 → 6:1 | - | clarify → clarify |
| custom_aero | 值相同；另查缺失项、未支持约束、冲突或额外事实 | aero_shape, aero_coef | ready → clarify |
| budget_missing_price | budget_cny: 1500 → None; budget_scope: motor_set → None | - | clarify → clarify |

完整逐条结果见同目录JSON报告与predictions.jsonl。

基准SHA256：`e8ee3ef0c1355c99f64db0999780d4c849086bf2d13aec808da4e1de3f4f8a90`

运行时间（UTC）：2026-10-23T04:52:13.778369+00:00
