# Selection V2 动态权重改造任务计划书

## 1. 项目目标

在不破坏当前对外使用平台的前提下，为 rflysim/FlyEval 增加一套可选的 Selection V2 推荐算法。

V2 应支持：

- 默认 profile 权重；
- 用户手动调权重；
- AI 或规则生成动态权重；
- 物理约束兜底；
- 非线性多目标评分；
- 结果多样性控制；
- 旧前端表格兼容输出；
- 旧算法一键回退。

## 2. 工作原则

1. 线上旧算法不动。
2. 新算法先做 URL 开关测试。
3. 页面主体尽量保持原样。
4. 推荐倾向默认折叠。
5. 所有安全约束先于权重评分。
6. AI 只给权重建议，不直接决定安全阈值。
7. 先可解释、可控，再考虑 ML 增强。

## 3. 阶段规划

### 阶段 0：现状基线确认

目标：

确认当前数据和接口状态，作为后续回归基准。

任务：

- 确认 `remodel` 行数；
- 确认 `remodel_uavprop10k_stage` 行数；
- 确认 `remodel_uavprop10k_test` 行数；
- 测试 `ReCalcReq.php`；
- 测试 `ReCalcReq_uavprop10k_test.php`；
- 测试 `ajaxReCalc.js` 的接口切换。

验收：

- 旧接口返回正常；
- 新数据测试接口返回正常；
- 页面默认行为不变。

### 阶段 1：建立算法评估用例集

目标：

先固定一批典型输入，避免后续靠感觉判断算法好坏。

建议新增：

```text
rflysim.com/docs/selection_eval_cases.csv
```

测试用例：

| 场景 | 机型 | 总重 | 续航 | 海拔 | 用途 |
| --- | --- | --- | --- | --- | --- |
| 轻载航拍 | 4 轴 | 3 kg | 20 min | 0 m | 航拍 |
| 中型巡检 | 4 轴 | 8 kg | 25 min | 0 m | 巡检 |
| 植保载重 | 4 轴 | 20 kg | 15 min | 0 m | 植保 |
| 大载重 | 4 轴 | 40 kg | 17 min | 0 m | 载重 |
| 高海拔航拍 | 4 轴 | 8 kg | 20 min | 3000 m | 航拍 |
| 极限续航 | 4 轴 | 8 kg | 60 min | 0 m | 悬停 |
| 极限载重 | 6 轴 | 60 kg | 15 min | 0 m | 载重 |

任务：

- 把每个用例编码成旧 `key`；
- 运行旧算法；
- 运行新数据旧算法；
- 保存结果快照；
- 后续 V2 与这些结果对比。

验收：

- 每个用例都能复现；
- 包含正常、重载、高海拔、极限/无解输入。

### 阶段 2：权重配置和偏好数据模型

目标：

把权重从代码里抽出来，支持动态权重。

建议新增：

```text
rflysim.com/php/config/selection_profiles.json
rflysim.com/php/config/selection_v2_defaults.json
```

任务：

- 定义 profile；
- 定义权重维度；
- 建立旧设计目的 index 到 profile 的映射；
- 实现权重校验规则；
- 实现归一化规则；
- 设计 `pref` JSON 格式。

验收：

- 没有传 `pref` 时能加载默认 profile；
- 传入非法 `pref` 时自动回退；
- 最终权重始终有效；
- 每个旧设计目的都有对应 profile。

### 阶段 3：V2 后端接口

目标：

新增独立接口，不替换旧接口。

建议新增：

```text
rflysim.com/php/ReCalcReq_v2.php
rflysim.com/php/selection_v2_engine.php
```

任务：

- 解析旧 `key`；
- 解析 `pref`；
- 加载并合成最终权重；
- 查询候选数据；
- 计算物理指标；
- 执行硬约束筛选；
- 执行非线性评分；
- 执行结果多样性控制；
- 输出旧格式结果；
- 写入日志。

验收：

- `ReCalcReq_v2.php` 能用 CLI 调通；
- 能返回前端兼容格式；
- 旧接口完全不受影响；
- 异常输入不会触发 PHP fatal error。

### 阶段 4：页面最小改动

目标：

添加用户可调权重能力，但不改变原页面主体。

涉及文件：

```text
rflysim.com/recalc.html
rflysim.com/recalc_assistant.html
rflysim.com/js/ajaxReCalc.js
rflysim.com/css/style.css
```

任务：

- 在现有表单旁增加 `推荐倾向` 按钮；
- 默认折叠；
- 展开后显示 5 组离散档位；
- 添加“恢复用途默认”；
- 添加“应用并计算”；
- 添加 AI/任务推荐倾向；
- `ajaxReCalc.js` 支持收集权重；
- `?algo=v2` 时请求 V2 接口；
- 旧接口请求不带或忽略 `pref`。

验收：

- 页面默认视觉变化很小；
- 不打开推荐倾向时体验和旧版一致；
- 离散档位能正确生成 `pref`；
- V2 请求能带上 `pref`；
- 结果表格不需要改。

### 阶段 5：智能建议第一版

目标：

先用规则实现“AI 动态权重”的产品形态，后续再接大模型。

任务：

- 根据设计目的生成基础建议；
- 根据总重调整载重/轻量化权重；
- 根据续航目标调整续航权重；
- 根据海拔调整安全权重；
- 将建议映射为离散档位；
- 标记来源为 `smart_suggest`。

验收：

- 航拍、植保、载重、高海拔场景生成不同权重；
- 用户可以继续手动修改；
- 后端仍做权重校验。

阶段产物：

```text
rflysim.com/docs/selection_stage5_smart_suggest_results.csv
rflysim.com/php/tools/sample_pref_smart_suggest.json
```

### 阶段 6：算法对比脚本

目标：

用固定用例比较旧算法、新数据旧算法、V2。

建议新增：

```text
rflysim.com/tools/compare_selection_algorithms.py
```

任务：

- 读取 `selection_eval_cases.csv`；
- 调用三个接口；
- 解析返回结果；
- 统计有解/无解；
- 统计推荐数量；
- 对比续航、余载、电压、品牌多样性、型号多样性；
- 输出对比 Markdown 或 CSV。

验收：

- 每个测试用例都有三套结果；
- 可以看出 V2 的差异；
- 异常或退化案例有记录。

阶段产物：

```text
rflysim.com/tools/compare_selection_algorithms.py
rflysim.com/docs/selection_stage6_algorithm_comparison.csv
```

### 阶段 7：内部 QA 和调参

目标：

在上线前调好 V2 的权重和惩罚参数。

任务：

- 检查正常用例；
- 检查大载重用例；
- 检查高海拔用例；
- 检查无解用例；
- 检查恶意/错误 `pref`；
- 检查运行耗时；
- 检查 Top 8 是否过于相似；
- 调整 profile 和评分参数。

验收：

- 无 PHP fatal error；
- V2 输出稳定；
- V2 推荐结果不明显劣于旧算法；
- 极端输入能安全返回无解或弱匹配结果；
- 运行时间可接受。

阶段产物：

```text
rflysim.com/tools/qa_selection_v2.py
rflysim.com/docs/selection_stage7_v2_qa_results.csv
```

### 阶段 8：灰度发布

目标：

先内部可用，再逐步扩大。

任务：

- 开启 `?algo=v2` 隐藏测试模式；
- 编写内部使用说明；
- 记录 V2 请求日志；
- 收集用户或内部反馈；
- 与旧算法结果对比。

验收：

- 默认用户仍走旧算法；
- 内部人员能访问 V2；
- 出问题可立即去掉 URL 参数回退。

阶段产物：

```text
rflysim.com/tools/summarize_selection_v2_log.py
rflysim.com/docs/selection_stage8_v2_log_summary.csv
```

过程性灰度说明和阶段报告已清理，关键结论汇总到 `selection_v2_archive_index_zh.md`。

### 阶段 9：是否默认启用 V2 的决策

决策依据：

- V2 是否通过全部评估用例；
- V2 是否产生不安全推荐；
- V2 是否明显提升结果多样性；
- V2 是否运行足够快；
- 用户反馈是否更好；
- 旧算法是否仍需要作为经典模式保留。

可能结果：

- V2 继续作为可选算法；
- V2 只对 UAVProp-10K 新数据模式默认启用；
- V2 全量默认启用；
- 旧算法保留为 Classic Mode。

阶段产物：

```text
rflysim.com/docs/selection_v2_stage9_default_enable_decision_report.md
rflysim.com/docs/selection_v2_stage9_decision_matrix.csv
```

阶段结论：

- 暂不将 V2 全量设置为线上默认算法；
- V2 继续通过 `recalc.html?algo=v2` 作为统一新版内部灰度模式；
- 统一新版入口同时包含 UAVProp-10K 合并数据、Selection V2、动态权重面板、智能建议权重和 AI 选型助手；
- 旧生产算法继续作为默认路径和 Classic Mode 基线保留；
- 后续可在真实反馈稳定后，优先评估“V2 + UAVProp-10K 新数据测试模式”的扩大灰度；
- 全量默认前仍建议补充真实用户反馈、重载/植保人工评审和 SQL 粗筛优化。

## 4. 工作拆分

### 后端

- 配置文件读取；
- profile 映射；
- `pref` 解析；
- 权重校验和归一化；
- 候选 SQL 查询；
- 物理指标计算；
- 硬约束筛选；
- 非线性评分；
- Top-K 多样性选择；
- 旧格式输出；
- 日志记录；
- CLI 测试。

### 前端

- 推荐倾向入口；
- 折叠面板；
- 离散档位组件；
- 恢复用途默认；
- 应用并计算；
- AI/任务推荐倾向；
- 收集 `pref`；
- `?algo=v2` 接口切换；
- 保持旧结果表格。

### 数据与测试

- 评估用例；
- 旧算法结果快照；
- V2 结果快照；
- 对比报告；
- 异常数据检查；
- 高海拔测试；
- 大载重测试。

## 5. 建议时间线

### 第 1 周

- 完成基线确认；
- 建立测试用例；
- 建立 profile JSON；
- 建立 V2 接口骨架。

### 第 2 周

- 实现物理反算；
- 实现硬约束；
- 实现非线性评分；
- 实现旧格式输出；
- 完成 CLI 测试。

### 第 3 周

- 实现最小前端推荐倾向设置；
- 实现 `?algo=v2`；
- 实现规则版智能建议；
- 完成 HTTP/AJAX 测试。

### 第 4 周

- 完成算法对比脚本；
- 跑完整测试集；
- 调整权重和评分参数；
- 内部灰度发布；
- 输出是否默认启用 V2 的决策报告。

## 6. 风险与应对

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| V2 推荐质量不如旧算法 | 影响用户信任 | 旧算法默认保留，V2 先灰度 |
| 页面改动影响老用户 | 体验退化 | 推荐倾向默认折叠 |
| AI 权重不合理 | 推荐偏差 | 后端校验、归一化、硬约束兜底 |
| 新数据存在极端值 | 推荐异常 | 数据 sanity filter 和惩罚项 |
| PHP 环境老旧 | JSON/兼容问题 | 简化 JSON，非法时回退 |
| V2 运行慢 | 页面响应差 | SQL 粗筛、候选数量上限 |
| 输出格式变化破坏表格 | 前端 bug | 第一版坚持旧格式输出 |

## 7. 验收清单

后端：

- [x] V2 能解析旧 `key`；
- [x] V2 能解析可选 `pref`；
- [x] V2 能加载默认 profile；
- [x] 权重能校验和归一化；
- [x] 能执行硬约束；
- [x] 能执行非线性评分；
- [x] 能执行多样性控制；
- [x] 能输出旧格式；
- [x] 能记录日志；
- [x] 异常输入不 fatal。

前端：

- [x] 默认页面几乎不变；
- [x] 推荐倾向默认折叠；
- [x] 离散档位可用；
- [x] 恢复用途默认可用；
- [x] 智能建议可用；
- [x] `?algo=v2` 能请求 V2；
- [x] 旧接口仍可用；
- [x] 结果表格不改。

测试：

- [x] 旧算法测试通过；
- [x] 新数据旧算法测试通过；
- [x] V2 测试通过；
- [x] 高海拔用例通过；
- [x] 大载重用例通过；
- [x] 无解用例安全返回；
- [x] 错误 `pref` 自动回退；
- [x] 无 PHP fatal error。

## 8. 最终建议

第一阶段不要追求“一步到位的 AI 算法”。最稳妥、收益最大的版本是：

```text
V2 = 数据库粗筛 + 物理约束 + 动态权重 + 非线性评分 + 结果多样性
```

这样既能明显改善推荐质量，又能保持旧页面、旧接口、旧算法回退路径。AI 动态权重应先作为权重建议层接入，而不是直接控制推荐安全边界。

## 9. V2.1 后续规划：反馈驱动 Profile

新增规划文档：

```text
rflysim.com/docs/selection_v21_feedback_profile_design_zh.md
rflysim.com/docs/selection_v21_feedback_profile_task_plan_zh.md
```

V2.1 建议把用户反馈作为动态推荐倾向的依据，但不直接修改安全边界，也不直接覆盖静态 profile。

推荐路线：

- 先增加任务理解卡片；
- 再增加轻量反馈入口；
- 将反馈写入 `selection_v2_feedback.log`；
- 用离线分析生成 `profile_delta` 建议；
- AI/任务推荐倾向可逐步参考 feedback profile；
- 静态 `selection_profiles.json` 只在人工评审和回归测试后更新。

核心原则：

```text
反馈 -> 动态权重建议 -> 人工评审 -> 可选静态 profile 更新
```

阶段 10-12 已完成最小反馈闭环：

```text
rflysim.com/php/SelectionV2Feedback.php
rflysim.com/logreport/selection_v2_feedback.log
```

阶段 13 已完成反馈分析脚本和首轮报告：

```text
rflysim.com/tools/analyze_selection_v2_feedback.py
rflysim.com/docs/selection_v21_feedback_profile_report.md
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

当前样本量不足，`selection_v21_feedback_profile_suggestions.json` 暂只作为链路验证，不建议直接用于动态推荐。
