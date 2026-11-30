# Selection V2 阶段 7 内部 QA 和调参报告

日期：2026-06-05

## 1. QA 范围

本阶段用固定 7 个用例检查 V2 默认动态权重和 V2 智能建议，并额外检查错误 key、非法 `pref` 和零权重 `pref`。

完整 CSV：

```text
rflysim.com/docs/selection_stage7_v2_qa_results.csv
```

## 2. 验收规则

| 指标 | 阈值 |
| --- | --- |
| 候选数量 | Top 8 返回完整 |
| error | 为空 |
| 首选续航 | 不低于目标续航的 98% |
| 首选余载 | 不低于 `max(0.1 kg, 总重 * 5%)` |
| Top 8 品牌数 | 至少 3 |
| Top 8 电机系列数 | 至少 4 |
| Top 8 电压档数 | 至少 3 |
| CLI 单次耗时 | 不超过 3000 ms |

## 3. 汇总

| 项目 | 数值 |
| --- | ---: |
| case 检查数 | 14 |
| special 检查数 | 3 |
| 失败项 | 0 |
| 平均耗时 ms | 388.1 |
| 最大耗时 ms | 456.5 |

## 4. V2 用例结果

| 用例 | 算法 | 续航 | 余载 | 品牌/系列/电压 | 耗时 ms | 结论 |
| --- | --- | ---: | ---: | --- | ---: | --- |
| `light_aerial_photo` | `v2_dynamic_weights` | 20.0 | 0.6 | 4/7/4 | 449.23 | 通过 |
| `light_aerial_photo` | `v2_smart_suggest` | 20.0 | 0.6 | 5/7/3 | 456.53 | 通过 |
| `medium_inspection` | `v2_dynamic_weights` | 25.1 | 1.7 | 3/6/5 | 412.33 | 通过 |
| `medium_inspection` | `v2_smart_suggest` | 25.1 | 1.7 | 3/6/5 | 431.56 | 通过 |
| `plant_protection` | `v2_dynamic_weights` | 15.2 | 4.9 | 4/5/4 | 370.53 | 通过 |
| `plant_protection` | `v2_smart_suggest` | 15.2 | 4.9 | 4/5/3 | 375.13 | 通过 |
| `heavy_payload` | `v2_dynamic_weights` | 17.0 | 12.0 | 5/6/3 | 346.82 | 通过 |
| `heavy_payload` | `v2_smart_suggest` | 17.2 | 11.2 | 5/6/3 | 356.05 | 通过 |
| `high_altitude_aerial_photo` | `v2_dynamic_weights` | 19.9 | 2.2 | 4/7/4 | 411.7 | 通过 |
| `high_altitude_aerial_photo` | `v2_smart_suggest` | 20.0 | 1.8 | 5/8/4 | 417.69 | 通过 |
| `extreme_endurance` | `v2_dynamic_weights` | 60.7 | 0.7 | 4/7/3 | 343.58 | 通过 |
| `extreme_endurance` | `v2_smart_suggest` | 60.4 | 0.6 | 4/6/3 | 350.35 | 通过 |
| `extreme_payload` | `v2_dynamic_weights` | 15.1 | 12.0 | 5/6/4 | 353.6 | 通过 |
| `extreme_payload` | `v2_smart_suggest` | 15.1 | 12.0 | 5/6/4 | 357.95 | 通过 |

## 5. 异常输入

| 检查 | error | 候选数 | 耗时 ms | 结论 |
| --- | --- | ---: | ---: | --- |
| `invalid_key` | `12` | 0 | 37.81 | 通过 |
| `invalid_pref` | `` | 8 | 492.88 | 通过 |
| `zero_weight_pref` | `` | 8 | 460.71 | 通过 |

## 6. 调参结论

本轮 QA 未发现必须立即调整的失败项，暂不修改 profile 和评分函数。

已完成的工程调参准备：

- Top 8 多样性阈值已改为读取 `selection_v2_defaults.json` 中的 `diversity_limits`，默认值仍为品牌 3、系列 2、电压档 3，不改变本轮默认结果。

保留的调参观察：

- V2 在重载/植保场景首选余载低于旧算法，但仍高于 QA 余载底线；这更像是安全余量和多样性排序带来的取舍，阶段 8 灰度前可结合人工偏好继续调。
- V2 单次 CLI 耗时低于 3000 ms，短期可接受；上线前仍建议做 SQL 粗筛优化。
- `extreme_endurance` 当前 V2 能返回满足续航的首选，不需要沿用旧算法 warning `33`。

## 7. 下一步

进入阶段 8：灰度发布准备。建议补充内部使用说明、V2 日志观察方式和回退说明。
