# RflySim/FlyEval 选型平台 Selection V2 归档索引

归档日期：2026-06-08

本文用于归档本轮 RflySim/FlyEval 多旋翼动力选型平台改造工作，便于后续继续开发、内部灰度测试或回滚定位。

## 1. 一句话结论

当前不替换线上默认算法。

```text
默认公开入口：recalc.html
默认公开接口：php/ReCalcReq.php
统一新版灰度入口：recalc.html?algo=v2
统一新版灰度接口：php/ReCalcReq_v2.php
```

统一新版灰度入口已经把新数据、Selection V2、动态推荐倾向、智能建议、AI 选型助手和反馈闭环合在一起；默认公开入口仍保持旧体验。

## 2. 当前状态

| 模块 | 状态 | 说明 |
| --- | --- | --- |
| 旧生产入口 | 保留 | `recalc.html` 默认仍走旧算法 |
| 旧生产接口 | 保留 | `php/ReCalcReq.php` 未替换 |
| 旧数据库表 | 保留 | `remodel` 不覆盖 |
| UAVProp-10K 合并数据 | 已完成测试表 | 影子表 `remodel_uavprop10k_test` |
| Selection V2 | 已完成灰度版 | 物理硬约束 + 动态权重 + 非线性评分 + 多样性控制 |
| 推荐倾向 UI | 已完成 | 离散档位：`不参与 / 低 / 中 / 高 / 优先` |
| 智能建议 | 已完成规则版 | 根据任务参数生成动态推荐倾向 |
| AI 选型助手 | 已并入 V2 入口 | Enter 发送，Shift+Enter 换行 |
| V2.1 反馈闭环 | 已完成最小闭环 | 反馈写入 JSONL，不自动改 profile |
| 默认启用 V2 | 暂不启用 | 继续内部灰度和真实反馈观察 |

## 3. 数据归档

### 3.1 转换产物

| 文件 | 说明 |
| --- | --- |
| `UAVProp-10K.csv` | 原始 10303 个测试点 |
| `RemodelData_new_regenerated.csv` | 重新生成的 remodel 格式 CSV，797 条组合 |
| `convert_uavprop_to_remodel.py` | UAVProp-10K 到 remodel CSV 的转换脚本 |
| `prepare_remodel_uavprop10k_merge_sql.py` | 生成数据库合并 SQL 的脚本 |
| `merge_uavprop10k_into_remodel_test.sql` | 影子表合并 SQL |

### 3.2 数据规则

- 按“电机型号 + 螺旋桨 + 电压簇”聚合，电压簇阈值为 `2.0V`。
- `MaxThrustKg` 在 CSV 中保持 kg，与 `RemodelData_new.csv` 一致。
- 导入数据库时 `MaxThrustKg` 乘 1000，适配旧 PHP 中按 g 回算的逻辑。
- 导入数据库时把实测电压转为电池串数，例如 `88.26V -> 24S`。
- 型号和桨名做 ASCII 化处理，避免 `II/III/X/()` 等显示和匹配问题。
- 小桨桨径解析已修正，例如 `3020X2 -> 3`、`GF 5040X3 -> 5`、`9450 -> 9.4`。

### 3.3 数据库策略

| 表 | 行数 | 用途 |
| --- | ---: | --- |
| `remodel` | 1438 | 旧生产表，不改 |
| `remodel_uavprop10k_stage` | 797 | 本次导入 stage 表 |
| `remodel_uavprop10k_test` | 2235 | 旧表复制后合并新数据的测试表 |

## 4. 算法与交互归档

### 4.1 Selection V2

V2 的核心算法：

```text
数据库候选粗筛
  -> 物理硬约束
  -> 动态权重合成
  -> 非线性多目标评分
  -> Top-K 多样性控制
  -> 旧表格格式输出
```

关键原则：

- 安全约束先于权重评分；
- AI 和用户权重只影响排序，不控制安全边界；
- 非法 `pref` 自动回退默认 profile；
- 旧接口和旧算法可直接回退。

### 4.2 推荐倾向 UI

用户看到的是离散档位，不直接显示百分比：

```text
不参与 / 低 / 中 / 高 / 优先
```

内部再映射为数值权重，用于排序评分。这样比百分比更直观，也减少用户误以为“百分比等于安全阈值”的风险。

### 4.3 AI 选型助手

AI 选型助手已并入统一新版入口：

```text
recalc.html?algo=v2
```

交互状态：

- Enter 自动发送；
- Shift+Enter 换行；
- 发送后输入框清空；
- 已去掉单独“解析需求”按钮；
- `recalc_assistant.html` 重定向到 `recalc.html?algo=v2`。

### 4.4 反馈闭环

反馈入口在 AI 助手内：

- `有用`
- `不合适`
- 不合适原因：更长续航、更大载重、更保守、更轻、首选不合理、结果太少

约束：

- 同一轮结果只能提交一次反馈；
- 用户重新“填入并计算”后解锁下一轮反馈；
- 反馈写入 `rflysim.com/logreport/selection_v2_feedback.log`；
- 当前反馈只用于离线分析，不自动修改 `selection_profiles.json`。

## 5. 代码清单

### 5.1 前端

| 文件 | 说明 |
| --- | --- |
| `rflysim.com/recalc.html` | 旧入口和 V2 统一入口共用页面 |
| `rflysim.com/recalc_assistant.html` | 重定向到 `recalc.html?algo=v2` |
| `rflysim.com/js/ajaxReCalc.js` | 旧/V2 接口切换、推荐倾向 UI、V2 pref 收集 |
| `rflysim.com/js/uav-assistant-widget.js` | AI 助手、任务理解卡片、反馈交互 |
| `rflysim.com/css/uav-assistant-widget.css` | AI 助手和任务卡片样式 |

### 5.2 后端

| 文件 | 说明 |
| --- | --- |
| `rflysim.com/php/ReCalcReq.php` | 旧生产接口，保留 |
| `rflysim.com/php/ReCalcReq_uavprop10k_test.php` | 新数据旧算法测试接口 |
| `rflysim.com/php/ReCalcReq_v2.php` | V2 统一灰度接口 |
| `rflysim.com/php/selection_v2_engine.php` | V2 评分和筛选核心 |
| `rflysim.com/php/selection_v2_preferences.php` | profile、pref 校验和合成 |
| `rflysim.com/php/SelectionV2Feedback.php` | V2.1 反馈日志接口 |

### 5.3 配置

| 文件 | 说明 |
| --- | --- |
| `rflysim.com/php/config/selection_profiles.json` | 静态 profile 配置 |
| `rflysim.com/php/config/selection_v2_defaults.json` | V2 默认配置 |

### 5.4 工具

| 文件 | 说明 |
| --- | --- |
| `rflysim.com/tools/compare_selection_algorithms.py` | 旧算法、新数据旧算法、V2 对比 |
| `rflysim.com/tools/qa_selection_v2.py` | V2 QA 回归 |
| `rflysim.com/tools/summarize_selection_v2_log.py` | V2 请求日志汇总 |
| `rflysim.com/tools/analyze_selection_v2_feedback.py` | V2.1 反馈分析 |

## 6. 归档文档

### 6.1 总体设计与计划

- [Selection V2 动态权重设计方案](selection_v2_dynamic_weights_design_zh.md)
- [Selection V2 动态权重任务计划书](selection_v2_dynamic_weights_task_plan_zh.md)
- [Selection V2.1 反馈驱动 Profile 设计方案](selection_v21_feedback_profile_design_zh.md)
- [Selection V2.1 反馈驱动 Profile 任务计划书](selection_v21_feedback_profile_task_plan_zh.md)

### 6.2 结论与反馈报告

- [阶段 9：默认启用决策](selection_v2_stage9_default_enable_decision_report.md)
- [V2.1 反馈分析报告](selection_v21_feedback_profile_report.md)
- `selection_v21_feedback_profile_suggestions.json`

### 6.3 过程文档清理说明

阶段 0-8 的过程报告、灰度说明模板、日志摘要和英文重复稿已经清理。关键结论已合并到本文的“当前状态”“验证摘要”和“继续开发建议”中。

### 6.4 CSV 与证据文件

- `selection_eval_cases.csv`
- `selection_stage1_baseline_results.csv`
- `selection_stage3_v2_results.csv`
- `selection_stage5_smart_suggest_results.csv`
- `selection_stage6_algorithm_comparison.csv`
- `selection_stage7_v2_qa_results.csv`
- `selection_stage8_v2_log_summary.csv`
- `selection_v2_stage9_decision_matrix.csv`

## 7. 验证摘要

已完成的关键验证：

- 旧接口返回正常；
- 新数据旧算法测试接口返回正常；
- V2 接口可返回旧表格兼容格式；
- V2 固定评估用例无 error；
- V2 QA 中错误 `pref`、错误 key、零权重等异常输入安全回退；
- `node --check` 和 `php -l` 已用于关键 JS/PHP 文件；
- 前端 `recalc.html?algo=v2` 可访问；
- feedback AJAX 提交和 JSONL 写入成功。

阶段 6 对比摘要：

| 算法 | 用例数 | error | warning | 首选满足续航 | 平均品牌数 | 平均电压档数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `prod_old` | 7 | 0 | 1 | 6 | 2.7 | 2.1 |
| `uavprop10k_old_algo` | 7 | 0 | 0 | 5 | 2.1 | 2.3 |
| `v2_dynamic_weights` | 7 | 0 | 0 | 7 | 4.1 | 3.9 |
| `v2_smart_suggest` | 7 | 0 | 0 | 7 | 4.4 | 3.6 |

阶段 7 QA 摘要：

- 17 项检查通过；
- 平均耗时约 `684 ms`；
- 最大耗时约 `713 ms`。

阶段 13 反馈分析摘要：

- 原始反馈行数：5；
- 过滤烟测记录：2；
- 折叠重复 request：2；
- 进入分析反馈数：1；
- 当前样本量不足，不建议让反馈直接影响动态推荐。

## 8. 本地测试说明

### 8.1 页面入口

默认旧入口：

```text
http://127.0.0.1:8000/rflysim.com/recalc.html
```

统一新版灰度入口：

```text
http://127.0.0.1:8000/rflysim.com/recalc.html?algo=v2
```

AI 后端默认地址：

```text
http://127.0.0.1:5000
```

### 8.2 常用检查命令

```powershell
node --check rflysim.com\js\ajaxReCalc.js
node --check rflysim.com\js\uav-assistant-widget.js
php -l rflysim.com\php\ReCalcReq_v2.php
php -l rflysim.com\php\SelectionV2Feedback.php
python rflysim.com\tools\qa_selection_v2.py
python rflysim.com\tools\analyze_selection_v2_feedback.py
```

## 9. 继续开发建议

短期建议：

- 继续把 V2 作为内部灰度入口，不切默认；
- 收集真实任务反馈，过滤烟测和重复 request；
- 对重载、植保、高海拔场景做人工评审；
- 优先优化 SQL 粗筛，降低全量默认前的性能风险。

中期建议：

- 阶段 14 可以只读接入 `selection_v21_feedback_profile_suggestions.json`；
- 样本不足时继续完全使用规则版 smart_suggest；
- 样本充足后只让反馈影响 AI/任务推荐的初始倾向；
- 静态 `selection_profiles.json` 仍需人工评审和阶段 6/7 回归后再修改。

上线前必须保持：

- 旧入口可回退；
- 旧接口可回退；
- AI 和反馈不控制安全硬约束；
- 新数据导入使用影子表或可回滚方案；
- 真实用户反馈足够稳定后再考虑默认启用 V2。
