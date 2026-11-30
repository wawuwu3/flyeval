# Selection V2 阶段 6 算法对比报告

日期：2026-06-05

## 1. 对比范围

本报告使用 `selection_eval_cases.csv` 的 7 个固定用例，对比 4 条路径：

| 算法 | 说明 |
| --- | --- |
| `prod_old` | 旧生产算法 |
| `uavprop10k_old_algo` | 新数据旧算法 |
| `v2_dynamic_weights` | V2 默认动态权重 |
| `v2_smart_suggest` | V2 智能建议 |

完整 CSV 结果见：

```text
rflysim.com/docs/selection_stage6_algorithm_comparison.csv
```

## 2. 汇总

| 算法 | 用例数 | 平均候选数 | error 数 | warning 数 | 首选满足续航数 | 平均品牌数 | 平均电压档数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `prod_old` | 7 | 8.0 | 0 | 1 | 6 | 2.7 | 2.1 |
| `uavprop10k_old_algo` | 7 | 8.0 | 0 | 0 | 5 | 2.1 | 2.3 |
| `v2_dynamic_weights` | 7 | 8.0 | 0 | 0 | 7 | 4.1 | 3.9 |
| `v2_smart_suggest` | 7 | 8.0 | 0 | 0 | 7 | 4.4 | 3.6 |

## 3. 各用例首选结果

| 用例 | 场景 | 算法 | 首选电机 | 首选桨 | 电池 | 续航 | 余载 | warning/error |
| --- | --- | --- | --- | --- | --- | ---: | ---: | --- |
| `light_aerial_photo` | 轻载航拍 | `prod_old` | JFRC U2216 KV1250 | APC 10x4.7 | LiPo 3S-11.1V-25C-14000mAh | 20.3 | 1.1 | 无 |
| `light_aerial_photo` | 轻载航拍 | `uavprop10k_old_algo` | T-MOTOR MN4004 KV400 | T-MOTOR 14X4.8CF | LiPo 6S-22.2V-30C-5300mAh | 20.2 | 1.3 | 无 |
| `light_aerial_photo` | 轻载航拍 | `v2_dynamic_weights` | T-MOTOR MT2826 KV380 | T-MOTOR 16*5.4CF | LiPo 4S-14.8V-25C-6800mAh | 20 | 0.6 | 无 |
| `light_aerial_photo` | 轻载航拍 | `v2_smart_suggest` | T-MOTOR MT2826 KV380 | T-MOTOR 16*5.4CF | LiPo 4S-14.8V-25C-6800mAh | 20 | 0.6 | 无 |
| `medium_inspection` | 中型巡检 | `prod_old` | DJI E1200-4216 KV310 | DJI 17x6 | LiPo 6S-22.2V-25C-15000mAh | 24.8 | 3.2 | 无 |
| `medium_inspection` | 中型巡检 | `uavprop10k_old_algo` | Xoar TA6012 KV260 | Xoar PJP-T-L 21X6 | LiPo 6S-22.2V-35C-15000mAh | 25.7 | 3.1 | 无 |
| `medium_inspection` | 中型巡检 | `v2_dynamic_weights` | T-MOTOR U10 KV80 | T-MOTOR 26*8.5CF | LiPo 10S-37V-20C-7900mAh | 25.1 | 1.7 | 无 |
| `medium_inspection` | 中型巡检 | `v2_smart_suggest` | T-MOTOR U10 KV80 | T-MOTOR 26*8.5CF | LiPo 10S-37V-20C-7900mAh | 25.1 | 1.7 | 无 |
| `plant_protection` | 植保载重 | `prod_old` | T-MOTOR U10 KV80 | T-MOTOR 30*10.5CF | LiPo 12S-44.4V-25C-12000mAh | 14.9 | 9.7 | 无 |
| `plant_protection` | 植保载重 | `uavprop10k_old_algo` | T-MOTOR U8 lite L KV95 | G29X9.5 | LiPo 13S-48.1V-35C-14000mAh | 15 | 11 | 无 |
| `plant_protection` | 植保载重 | `v2_dynamic_weights` | T-MOTOR U13 KV85 | T-MOTOR 28*9.2CF (3PCS) | LiPo 12S-44.4V-35C-14000mAh | 15.2 | 4.9 | 无 |
| `plant_protection` | 植保载重 | `v2_smart_suggest` | T-MOTOR U13 KV85 | T-MOTOR 28*9.2CF (3PCS) | LiPo 12S-44.4V-35C-14000mAh | 15.2 | 4.9 | 无 |
| `heavy_payload` | 大载重 | `prod_old` | T-MOTOR U12 KV90 | T-MOTOR 32*11CF | LiPo 12S-44.4V-20C-34000mAh | 17.1 | 17.9 | 无 |
| `heavy_payload` | 大载重 | `uavprop10k_old_algo` | Xoar TA8020 KV80 | Xoar PJP-T-L 30X10 | LiPo 13S-48.1V-15C-37000mAh | 17 | 18.5 | 无 |
| `heavy_payload` | 大载重 | `v2_dynamic_weights` | Daulsky XM9025HD KV120 | Carbon 30x10 | LiPo 12S-44.4V-20C-51000mAh | 17 | 12 | 无 |
| `heavy_payload` | 大载重 | `v2_smart_suggest` | HLY Q11 KV85 | Carbon 38x9.5 | LiPo 12S-44.4V-30C-41000mAh | 17.2 | 11.2 | 无 |
| `high_altitude_aerial_photo` | 高海拔航拍 | `prod_old` | DJI E2000-6010 KV130 | DJI 21x7 | LiPo 12S-44.4V-35C-6300mAh | 20.1 | 3.5 | 无 |
| `high_altitude_aerial_photo` | 高海拔航拍 | `uavprop10k_old_algo` | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | LiPo 6S-22.2V-40C-11000mAh | 19.4 | 3.6 | 无 |
| `high_altitude_aerial_photo` | 高海拔航拍 | `v2_dynamic_weights` | SunnySky M80-110KV | T-MOTOR 32x11CF | LiPo 6S-22.2V-35C-7400mAh | 19.9 | 2.2 | 无 |
| `high_altitude_aerial_photo` | 高海拔航拍 | `v2_smart_suggest` | T-MOTOR U10 KV100 | T-MOTOR 29*9.5CF | LiPo 8S-29.6V-25C-8200mAh | 20 | 1.8 | 无 |
| `extreme_endurance` | 极限续航 | `prod_old` | T-MOTOR U8 KV170 | 18*6 wood prop | LiPo 12S-44.4V-15C-17000mAh | 43 | 0 | 33 |
| `extreme_endurance` | 极限续航 | `uavprop10k_old_algo` | Xoar TA6012 KV130 | Xoar PJP-T-L 21X6 | LiPo 13S-48.1V-20C-16000mAh | 56.2 | 0 | 无 |
| `extreme_endurance` | 极限续航 | `v2_dynamic_weights` | T-MOTOR U8 KV170 | T-MOTOR 29X9.5CF | LiPo 6S-22.2V-15C-30000mAh | 60.7 | 0.7 | 无 |
| `extreme_endurance` | 极限续航 | `v2_smart_suggest` | T-MOTOR U8 KV170 | T-MOTOR 28X9.2CF | LiPo 6S-22.2V-15C-30000mAh | 60.4 | 0.6 | 无 |
| `extreme_payload` | 极限载重 | `prod_old` | T-MOTOR U12 KV90 | T-MOTOR 32*11CF | LiPo 12S-44.4V-20C-45000mAh | 15.1 | 28.8 | 无 |
| `extreme_payload` | 极限载重 | `uavprop10k_old_algo` | Xoar TA8020 KV80 | Xoar PJP-T-L 30X10 | LiPo 13S-48.1V-15C-49000mAh | 15 | 30 | 无 |
| `extreme_payload` | 极限载重 | `v2_dynamic_weights` | Xoar TA130-30 KV98 | Xoar PJP-T-L 40X10 | LiPo 14S-51.8V-80C-51000mAh | 15.1 | 12 | 无 |
| `extreme_payload` | 极限载重 | `v2_smart_suggest` | Xoar TA130-30 KV98 | Xoar PJP-T-L 40X10 | LiPo 14S-51.8V-80C-51000mAh | 15.1 | 12 | 无 |

## 4. 观察

- 4 条路径都能对 7 个固定用例返回结果。
- 旧生产算法在 `extreme_endurance` 仍出现 warning `33`，这是阶段 1 已记录的基线行为。
- V2 默认动态权重在 7 个用例中首选结果均达到目标续航的 98% 阈值。
- V2 智能建议会改变部分排序，例如高海拔航拍从默认 V2 的 `SunnySky M80-110KV` 调整为更偏安全/载重余量的候选。
- V2 的 Top 8 多样性可从品牌数、电压档数继续观察；后续阶段 7 可据此调多样性阈值和评分函数。

## 5. 下一步

进入阶段 7：内部 QA 和调参。重点检查：

- V2 是否在正常用例中明显优于或不劣于旧算法；
- 极限用例是否需要更明确的 warning；
- Top 8 是否过于集中在同品牌、同系列、同电压档；
- V2 单次运行耗时是否需要 SQL 粗筛优化。
