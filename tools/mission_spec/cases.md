# 分层需求评测集 v1（待人工审核）

全部为显式规则构造的合成需求；不表示动力可行、数据库有解或任务能完成。

L0意图；L1部分参数；L2完整基础选型输入；L3附加工程约束。边界案例按信息量归层，另用标签区分难点。

| ID | 组 / 划分 | 层次 | 标签 | 预期决策 | 用户原文 |
|---|---|---|---|---|---|
| photo_L0 | photo / train | L0 | photo, completeness | clarify | 我需要用于航拍的无人机。 |
| photo_L1 | photo / train | L1 | photo, completeness | clarify | 用于航拍，整机重量3公斤，要求悬停20分钟。 |
| photo_L2 | photo / train | L2 | photo, completeness | ready | 四旋翼用于航拍，整机重量3公斤，悬停20分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。 |
| photo_L3 | photo / train | L3 | photo, completeness, unsupported_constraints | clarify | 四旋翼用于航拍，整机重量3公斤，悬停20分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离3公里，电机组预算1200元。 |
| inspection_L0 | inspection / train | L0 | inspection, completeness | clarify | 我需要用于行业巡检的无人机。 |
| inspection_L1 | inspection / train | L1 | inspection, completeness | clarify | 用于行业巡检，整机重量8公斤，要求悬停25分钟。 |
| inspection_L2 | inspection / train | L2 | inspection, completeness | ready | 四旋翼用于行业巡检，整机重量8公斤，悬停25分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。 |
| inspection_L3 | inspection / train | L3 | inspection, completeness, unsupported_constraints | clarify | 四旋翼用于行业巡检，整机重量8公斤，悬停25分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离4公里，电机组预算1700元。 |
| agriculture_L0 | agriculture / train | L0 | agriculture, completeness | clarify | 我需要用于植保喷洒的无人机。 |
| agriculture_L1 | agriculture / train | L1 | agriculture, completeness | clarify | 用于植保喷洒，整机重量20公斤，要求悬停15分钟。 |
| agriculture_L2 | agriculture / train | L2 | agriculture, completeness | ready | 四旋翼用于植保喷洒，整机重量20公斤，悬停15分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。 |
| agriculture_L3 | agriculture / train | L3 | agriculture, completeness, unsupported_constraints | clarify | 四旋翼用于植保喷洒，整机重量20公斤，悬停15分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离5公里，电机组预算2200元。 |
| delivery_L0 | delivery / dev | L0 | delivery, completeness | clarify | 我需要用于货运配送的无人机。 |
| delivery_L1 | delivery / dev | L1 | delivery, completeness | clarify | 用于货运配送，任务载荷2公斤，要求悬停30分钟。 |
| delivery_L2 | delivery / dev | L2 | delivery, completeness | ready | 六旋翼用于货运配送，任务载荷2公斤，悬停30分钟，海拔500米，普通LiPo电池，完整实测数据库，气动一般。 |
| delivery_L3 | delivery / dev | L3 | delivery, completeness, unsupported_constraints | clarify | 六旋翼用于货运配送，任务载荷2公斤，悬停30分钟，海拔500米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离6公里，电机组预算2700元。 |
| high_altitude_L0 | high_altitude / dev | L0 | high_altitude, completeness | clarify | 我需要用于高海拔航拍的无人机。 |
| high_altitude_L1 | high_altitude / dev | L1 | high_altitude, completeness | clarify | 用于高海拔航拍，整机重量8公斤，要求悬停20分钟。 |
| high_altitude_L2 | high_altitude / dev | L2 | high_altitude, completeness | ready | 四旋翼用于高海拔航拍，整机重量8公斤，悬停20分钟，海拔3000米，普通LiPo电池，完整实测数据库，气动一般。 |
| high_altitude_L3 | high_altitude / dev | L3 | high_altitude, completeness, unsupported_constraints | clarify | 四旋翼用于高海拔航拍，整机重量8公斤，悬停20分钟，海拔3000米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离7公里，电机组预算3200元。 |
| long_hover_L0 | long_hover / test | L0 | long_hover, completeness | clarify | 我需要用于悬停飞行的无人机。 |
| long_hover_L1 | long_hover / test | L1 | long_hover, completeness | clarify | 用于悬停飞行，整机重量8公斤，要求悬停60分钟。 |
| long_hover_L2 | long_hover / test | L2 | long_hover, completeness | ready | 四旋翼用于悬停飞行，整机重量8公斤，悬停60分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。 |
| long_hover_L3 | long_hover / test | L3 | long_hover, completeness, unsupported_constraints | clarify | 四旋翼用于悬停飞行，整机重量8公斤，悬停60分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离8公里，电机组预算3700元。 |
| heavy_L0 | heavy / test | L0 | heavy, completeness | clarify | 我需要用于最大载重的无人机。 |
| heavy_L1 | heavy / test | L1 | heavy, completeness | clarify | 用于最大载重，整机重量60公斤，要求悬停15分钟。 |
| heavy_L2 | heavy / test | L2 | heavy, completeness | ready | 六旋翼用于最大载重，整机重量60公斤，悬停15分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。 |
| heavy_L3 | heavy / test | L3 | heavy, completeness, unsupported_constraints | clarify | 六旋翼用于最大载重，整机重量60公斤，悬停15分钟，海拔0米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离9公里，电机组预算4200元。 |
| coaxial_L0 | coaxial / test | L0 | coaxial, completeness | clarify | 我需要用于行业巡检的无人机。 |
| coaxial_L1 | coaxial / test | L1 | coaxial, completeness | clarify | 用于行业巡检，机架加负载重量4公斤，要求悬停20分钟。 |
| coaxial_L2 | coaxial / test | L2 | coaxial, completeness | ready | X8共轴八桨用于行业巡检，机架加负载重量4公斤，悬停20分钟，海拔100米，普通LiPo电池，完整实测数据库，气动一般。 |
| coaxial_L3 | coaxial / test | L3 | coaxial, completeness, unsupported_constraints | clarify | X8共轴八桨用于行业巡检，机架加负载重量4公斤，悬停20分钟，海拔100米，普通LiPo电池，完整实测数据库，气动一般。仅使用6S电池，单程飞行距离10公里，电机组预算4700元。 |
| mass_g | unit_mass / train | L1 | units, mass_basis | clarify | 巡检任务载荷1250克。 |
| mass_kg | unit_mass / train | L1 | paraphrase, mass_basis | clarify | 巡检任务载荷1.25公斤。 |
| mass_ambiguous | ambiguous_mass / dev | L1 | ambiguity, mass_basis | clarify | 巡检用，重量2.75公斤。 |
| mass_conflict | contradictory_mass / test | L1 | conflict, mass_basis | conflict | 载荷必须是2公斤，同时载荷必须是3公斤，两个条件都不能改。 |
| mass_negative | invalid_mass / dev | L1 | invalid_number | conflict | 载荷要求是-2公斤。 |
| duration_hours | unit_duration / train | L1 | units, endurance_basis | clarify | 悬停时间0.75小时。 |
| duration_seconds | unit_duration / train | L1 | units, endurance_basis | clarify | 悬停时间2700秒。 |
| duration_ambiguous | ambiguous_duration / dev | L1 | ambiguity, endurance_basis | clarify | 行业巡检，续航要求27分钟。 |
| duration_mission | mission_duration / test | L1 | endurance_basis, unsupported_constraints | clarify | 行业巡检，完整任务包括前飞和停留共27分钟。 |
| height_asl_agl | height_basis / dev | L1 | altitude_vs_height, unsupported_constraints | clarify | 行业巡检，海拔1200米，离地飞行高度80米。 |
| distance_one_way | distance_basis / train | L1 | units, distance_basis | clarify | 配送任务，单程飞行距离1250米。 |
| distance_round_trip | distance_basis / train | L1 | distance_basis | clarify | 配送任务，往返总飞行距离1.25公里。 |
| distance_ambiguous | ambiguous_distance / test | L1 | ambiguity, distance_basis | clarify | 配送任务，飞行距离7公里。 |
| budget_aircraft | budget_scope / dev | L1 | budget_scope, unsupported_constraints | clarify | 航拍，整机总预算不超过8000元。 |
| budget_ambiguous | budget_scope / dev | L1 | ambiguity, budget_scope | clarify | 航拍，预算8000元。 |
| battery_cells | battery_restriction / test | L1 | battery_cells, unsupported_constraints | clarify | 六旋翼巡检，只用8S锂离子电池。 |
| budget_negative | invalid_budget / test | L1 | invalid_number, budget_scope | conflict | 航拍，电机组预算-500元。 |
| fixed_wing | scope / test | L1 | out_of_scope | out_of_scope | 我要固定翼做行业巡检。 |
| new_task_reset | conversation / test | L1 | new_task, history | clarify | 换个新任务，我要航拍无人机。 |
| update_duration | conversation / test | L3 | update, history | ready | 保持当前其他参数，悬停时间改为29分钟。 |
| update_mass | conversation / test | L3 | update, history | ready | 保持当前其他参数，整机重量改为5.5公斤。 |
| negative_altitude | negative_altitude / dev | L1 | altitude_vs_height, negative_valid | clarify | 行业巡检，海拔-300米。 |
| selector_mass_range | selector_range / test | L3 | selector_range, no_silent_clamping | clarify | 四旋翼巡检，整机500公斤，悬停23分钟，海拔200米，普通LiPo，完整实测数据库，气动一般。 |
| selector_time_range | selector_range / test | L3 | selector_range, no_silent_clamping | clarify | 四旋翼巡检，整机4.25公斤，悬停250分钟，海拔200米，普通LiPo，完整实测数据库，气动一般。 |
| speed_not_distance | number_disambiguation / train | L1 | number_disambiguation | clarify | 行业巡检，速度10米每秒，载荷1.75公斤。 |
| negated_airframe | negation / test | L1 | negation | clarify | 行业巡检，不要六旋翼，要四旋翼。 |
| custom_aero | custom_aero / dev | L3 | aero_custom | ready | 四旋翼巡检，整机4.25公斤，悬停23分钟，海拔200米，普通LiPo，完整实测数据库，自定义阻力系数2.65。 |
| budget_missing_price | price_coverage / test | L1 | price_coverage, unsupported_constraints | clarify | 配送，电机组预算1500元，没有价格记录的型号不能认定满足预算。 |
