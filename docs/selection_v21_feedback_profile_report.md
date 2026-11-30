# Selection V2.1 阶段 13 反馈分析报告

日期：2026-06-08

## 1. 数据来源

```text
rflysim.com/logreport/selection_v2_feedback.log
```

建议 JSON：

```text
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

## 2. 总览

| 指标 | 数值 |
| --- | ---: |
| 原始反馈行数 | 21 |
| JSON 解析失败行数 | 0 |
| 过滤烟测记录 | 3 |
| 折叠重复 request | 2 |
| 进入分析反馈数 | 16 |
| 分桶数 | 7 |

## 3. 反馈分布

| rating | count |
| --- | ---: |
| `not_suitable` | 10 |
| `useful` | 6 |

| tag | count |
| --- | ---: |
| `结果有用` | 6 |
| `想要更轻` | 3 |
| `想要更大载重` | 3 |
| `想要更保守` | 2 |
| `想要更长续航` | 1 |

## 4. Bucket 建议

| bucket | 样本 | 正/负 | confidence | 状态 | 主要反馈 | learned levels |
| --- | ---: | --- | ---: | --- | --- | --- |
| `cargo/light/extreme/low/4:1` | 1 | 1/0 | 0.0323 | `insufficient_samples` | 结果有用:1 | 续航=优先，载荷=高，效率=中，安全=优先，轻量=中 |
| `cargo/light/normal/low/4:1` | 3 | 0/3 | 0.0455 | `insufficient_samples` | 想要更长续航:1；想要更轻:1；想要更保守:1 | 续航=高，载荷=高，效率=低，安全=中，轻量=低 |
| `cargo/light/short/low/4:1` | 3 | 1/2 | 0.0606 | `insufficient_samples` | 想要更大载重:1；想要更保守:1；结果有用:1 | 续航=中，载荷=高，效率=低，安全=中，轻量=低 |
| `hover/light/normal/low/4:1` | 1 | 0/1 | 0.0161 | `insufficient_samples` |  | 续航=中，载荷=中，效率=中，安全=中，轻量=中 |
| `hover/light/short/low/4:1` | 3 | 3/0 | 0.0909 | `insufficient_samples` | 结果有用:3 | 续航=优先，载荷=低，效率=中，安全=中，轻量=低 |
| `inspection/medium/long/low/6:1` | 1 | 1/0 | 0.0323 | `insufficient_samples` | 结果有用:1 | 续航=优先，载荷=高，效率=高，安全=高，轻量=低 |
| `inspection/medium/normal/low/6:1` | 4 | 0/4 | 0.0588 | `insufficient_samples` | 想要更轻:2；想要更大载重:2 | 续航=高，载荷=中，效率=中，安全=中，轻量=低 |

## 5. 结论

- 当前样本量仍不足，建议只把本报告作为链路验证，不要让反馈影响动态推荐。
- 本报告不会修改 `selection_profiles.json`。
- 静态 profile 更新仍需人工评审并跑阶段 6/7 回归。

## 6. 下一步

进入阶段 14：反馈驱动 Smart Suggest。

建议先实现只读接入：读取 `selection_v21_feedback_profile_suggestions.json`，样本不足时仍完全使用规则版 smart_suggest。
