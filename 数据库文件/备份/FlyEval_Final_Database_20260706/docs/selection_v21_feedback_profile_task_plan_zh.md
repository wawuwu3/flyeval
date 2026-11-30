# Selection V2.1 反馈驱动 Profile 任务计划书

日期：2026-06-08

## 1. 阶段目标

在不影响旧版默认入口的前提下，为统一新版入口：

```text
recalc.html?algo=v2
```

增加轻量反馈闭环，让用户反馈逐步成为动态权重推荐的依据。

V2.1 不直接替换 V2.0，也不自动修改生产 profile。

## 2. 工作原则

1. 旧算法默认入口不动；
2. V2.1 只在 `?algo=v2` 下启用；
3. 反馈只影响推荐倾向，不影响安全硬约束；
4. 反馈先进入日志和离线分析，不直接改静态 profile；
5. 样本不足时仍使用规则版 smart_suggest；
6. 用户能理解反馈入口，不做复杂问卷；
7. 所有 profile 更新必须能被阶段 6/7 用例回归验证。

## 3. 阶段拆分

### 阶段 10：任务理解卡片

目标：

把用户输入和 AI/规则解析结果显示成一张可确认的任务卡。

任务：

- 在 AI 助手内显示任务摘要；
- 显示机型、重量类型、重量、续航、海拔、设计目的；
- 显示当前推荐倾向档位；
- 支持“填入页面”和“填入并计算”继续复用统一 V2 入口；
- 不改原表格。

验收：

- [x] 用户能看懂系统理解的任务；
- [x] AI 解析失败时，本地规则仍能生成任务卡；
- [x] 默认 `recalc.html` 不显示任务卡。

### 阶段 11：轻量反馈入口

目标：

让用户在结果生成后提供最小反馈。

任务：

- 增加“这组推荐有用吗？”；
- 增加 `有用` / `不合适`；
- `不合适` 后显示原因标签；
- 支持标签：
  - 想要更长续航；
  - 想要更大载重；
  - 想要更保守；
  - 想要更轻；
  - 首选不合理；
  - 结果太少；
- 反馈按钮放在 AI 助手或推荐倾向面板中，避免破坏原页面。

验收：

- [x] 反馈入口不挡住原表单和结果；
- [x] 用户不需要输入文字也能提交反馈；
- [x] 提交反馈后有明确状态提示。

### 阶段 12：反馈日志接口

目标：

新增 PHP 接口记录反馈。

建议新增：

```text
rflysim.com/php/SelectionV2Feedback.php
rflysim.com/logreport/selection_v2_feedback.log
```

任务：

- 接收 `POST` 或 `GET` feedback；
- 要求 `X-Requested-With: XMLHttpRequest`；
- 校验 event、tags、mission、preference；
- 写入 JSONL；
- 不记录敏感个人信息；
- PHP 5.5 兼容。

验收：

- [x] 正常反馈能写日志；
- [x] 非法 feedback 不产生 PHP fatal error；
- [x] 非 AJAX 访问被拒绝；
- [x] 日志可被 Python 工具读取。

### 阶段 13：反馈分析脚本

目标：

把反馈转成可读报告和 profile_delta 建议。

建议新增：

```text
rflysim.com/tools/analyze_selection_v2_feedback.py
rflysim.com/docs/selection_v21_feedback_profile_report.md
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

任务：

- 读取 `selection_v2_feedback.log`；
- 按 design、重量、续航、海拔、机型分桶；
- 统计正负反馈；
- 统计用户经常要求增强的方向；
- 输出各 bucket 的倾向均值；
- 输出建议的 profile_delta；
- 标出样本不足的 bucket。

验收：

- [x] 无反馈时能输出空报告；
- [x] 有测试反馈时能输出 bucket 统计；
- [x] 输出结果不直接覆盖 `selection_profiles.json`。

阶段产物：

```text
rflysim.com/tools/analyze_selection_v2_feedback.py
rflysim.com/docs/selection_v21_feedback_profile_report.md
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

阶段结论：

- 当前原始反馈 5 条；
- 过滤 `codex-smoke` 烟测 2 条；
- 折叠历史重复 request 2 条；
- 进入分析的真实反馈 1 条；
- 当前样本量不足，建议只作为链路验证，不进入阶段 14 的动态推荐读取。

### 阶段 14：反馈驱动 Smart Suggest

目标：

让 AI/任务推荐倾向同时参考规则和反馈。

建议新增：

```text
rflysim.com/php/config/selection_v2_feedback_profiles.json
```

任务：

- 前端仍显示离散档位；
- 后端或前端读取 feedback profile 建议；
- 当前任务命中 bucket 时，用 feedback_delta 修正规则建议；
- 样本不足时忽略 feedback_delta；
- confidence 设置上限，例如 `0.35`；
- 用户手动选择仍优先。

验收：

- 无 feedback profile 时行为与 V2.0 一致；
- 有 feedback profile 时，AI/任务推荐倾向能体现修正；
- 修正不影响硬约束；
- 异常配置能自动回退规则建议。

### 阶段 15：静态 Profile 更新评审

目标：

决定是否把长期稳定反馈写入静态 profile。

任务：

- 根据阶段 13 报告提出 profile 更新建议；
- 人工审核重载、植保、高海拔等敏感场景；
- 修改 `selection_profiles.json` 前先备份；
- 跑阶段 6 算法对比；
- 跑阶段 7 QA；
- 输出更新决策报告。

验收：

- 固定评估集无退化；
- V2 Top 8 多样性仍达标；
- 重载/植保结果通过人工评审；
- 可回滚到旧 profile。

## 4. 数据闭环

推荐闭环：

```text
用户任务
  -> AI/规则解析
  -> 推荐倾向离散档位
  -> V2 计算
  -> 用户反馈
  -> feedback.log
  -> 离线分析
  -> feedback profile_delta
  -> 下一轮 smart_suggest
```

静态 profile 更新闭环：

```text
feedback profile_delta
  -> 人工评审
  -> 修改 selection_profiles.json
  -> 阶段 6/7 回归
  -> 灰度发布
```

## 5. 验收清单

前端：

- [ ] 任务卡可读；
- [ ] 反馈入口简单；
- [ ] 推荐倾向仍是离散档位；
- [ ] 默认旧页面不显示 V2.1 UI；
- [ ] AI 失败时能降级本地规则。

后端：

- [ ] feedback 接口 PHP 5.5 兼容；
- [ ] feedback 日志 JSONL 可读；
- [ ] 非法输入不 fatal；
- [ ] 不记录敏感个人信息。

算法：

- [ ] feedback 不控制硬约束；
- [ ] 样本不足时不影响推荐；
- [ ] confidence 有上限；
- [ ] profile_delta 可解释；
- [ ] 静态 profile 更新前必须回归测试。

文档：

- [x] 输出阶段 10-12 反馈闭环实现报告；
- [x] 输出阶段 13 feedback 分析报告；
- [ ] 输出阶段 15 profile 更新决策报告。

## 6. 推荐优先级

第一轮建议只做：

1. 阶段 10：任务理解卡片；
2. 阶段 11：轻量反馈入口；
3. 阶段 12：反馈日志接口。

先把反馈收起来，再做 profile_delta 分析。

不要第一轮就让反馈自动改推荐结果。否则很难判断到底是算法变好了，还是被少量反馈带偏了。
