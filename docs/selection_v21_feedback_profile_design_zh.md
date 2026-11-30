# Selection V2.1 反馈驱动 Profile 与动态推荐倾向设计方案

日期：2026-06-08

## 1. 目标

V2.1 的目标不是继续堆更多按钮，而是让 Selection V2 逐步具备三种能力：

1. 用户更容易表达任务偏好；
2. 系统能解释为什么这样推荐；
3. 用户反馈能慢慢修正 profile 和智能推荐倾向。

核心思想：

```text
反馈不直接改安全边界，也不直接替换线上 profile。
反馈先进入统计层，形成候选 profile_delta，再用于动态推荐倾向和人工调参依据。
```

## 2. 现状基础

当前已经具备：

- 统一新版入口：`recalc.html?algo=v2`
- 新数据源：`remodel_uavprop10k_test`
- V2 后端：`php/ReCalcReq_v2.php`
- 静态 profile：`php/config/selection_profiles.json`
- 默认配置：`php/config/selection_v2_defaults.json`
- 推荐倾向 UI：离散档位 `不参与 / 低 / 中 / 高 / 优先`
- AI 选型助手：统一入口右下角浮窗
- V2 日志：`rflysim.com/logreport/selection_v2.log`

当前 V2 日志已经记录：

- mission；
- profile；
- source；
- weights；
- stats；
- duration；
- preference errors。

这些字段可以作为反馈学习的上下文基础。

## 3. V2.1 的产品形态

### 3.1 用户输入

保留原表单，同时允许用户通过 AI 助手描述任务。

推荐新增一个“任务理解卡片”，由 AI/规则生成：

```text
任务：外卖配送
机型：四旋翼
载荷：2 kg
续航：25 min
海拔：100 m
推荐倾向：载荷能力=高，续航时间=中，安全余量=高，能耗效率=中，整机轻量=低
```

用户不需要理解权重，只需要确认任务是否识别正确。

### 3.2 推荐倾向

继续使用离散档位：

```text
不参与 / 低 / 中 / 高 / 优先
```

内部映射为数值权重，例如：

| 档位 | 内部值 |
| --- | ---: |
| 不参与 | 0.00 |
| 低 | 0.25 |
| 中 | 0.50 |
| 高 | 0.75 |
| 优先 | 1.00 |

这些数值只参与排序，不能修改：

- 最大电流使用率；
- 推重比底线；
- 电池使用率；
- 候选数据 sanity filter；
- 无解/弱匹配 warning 规则。

### 3.3 结果解释

每条结果建议增加简短解释，不改变原表格列结构。第一版可以放在结果表格上方或 AI 助手里解释。

示例：

```text
首选方案：满足目标续航，载荷余量达标，电流余量较稳。
取舍：相比更轻方案，它更偏安全；相比更大载重方案，它续航更好。
```

建议把结果分成若干角色，而不是只显示一个线性 Top 8：

- 综合推荐；
- 更长续航；
- 更高安全余量；
- 更大载荷；
- 更轻量。

第一版可以只在解释文本里说明，不必立刻改表格结构。

## 4. 反馈类型

反馈分为显式反馈和隐式反馈。

### 4.1 显式反馈

用户主动表达：

- `有用`：当前结果符合预期；
- `不合适`：当前结果不符合预期；
- `更想要长续航`；
- `更想要大载重`；
- `更想要保守安全`；
- `更想要轻量`；
- `结果太少`；
- `结果太激进`；
- `首选不合理`。

显式反馈权重最高。

### 4.2 隐式反馈

用户行为自动记录：

- 用户是否使用 AI 解析结果；
- 用户是否接受 AI 填入参数；
- 用户是否使用 AI/任务推荐倾向；
- 用户是否手动调整推荐倾向；
- 用户最终是否点击“应用并计算”；
- 用户是否重复调整同一项倾向。

隐式反馈只能作为弱信号，不能单独决定 profile 更新。

## 5. 反馈日志设计

建议新增：

```text
rflysim.com/php/SelectionV2Feedback.php
rflysim.com/logreport/selection_v2_feedback.log
```

第一版仍使用 JSONL 文件，不急着建数据库表，降低部署风险。

单条反馈建议格式：

```json
{
  "time": "2026-06-08T10:00:00+08:00",
  "version": "2.1",
  "session_id": "local-anonymous-id",
  "request_id": "selection-v2-log-id-or-client-id",
  "event": "explicit_feedback",
  "feedback": {
    "rating": "useful",
    "tags": ["more_safety", "top1_ok"],
    "comment": ""
  },
  "mission": {
    "copter_type": "4:1",
    "weight_sign": 1,
    "total_weight": 2,
    "hover_time": 25,
    "altitude": 100,
    "design_purpose": 6
  },
  "preference": {
    "source": "smart_suggest",
    "levels": {
      "endurance": "medium",
      "payload": "high",
      "efficiency": "medium",
      "safety": "high",
      "lightweight": "low"
    },
    "weights": {
      "endurance": 0.25,
      "payload": 0.35,
      "efficiency": 0.10,
      "current_margin": 0.18,
      "thrust_margin": 0.12,
      "lightweight": 0.03,
      "voltage_conservative": 0.02
    }
  },
  "result": {
    "top1_motor": "T-MOTOR U10 KV80",
    "top1_prop": "T-MOTOR 26*8.5CF",
    "result_count": 8
  }
}
```

隐私原则：

- 不记录用户姓名、电话、邮箱；
- 不记录完整自然语言原文，除非用户明确提交；
- 不用原始 IP 做长期分析；
- 如果需要区分会话，只使用前端生成的匿名 session id；
- 对外上线前应提供“内部测试/反馈记录”的提示。

## 6. 反馈如何调 Profile

### 6.1 不直接改原 profile

原 profile 保持为稳定基线：

```text
php/config/selection_profiles.json
```

反馈学习产物单独保存：

```text
php/config/selection_v2_feedback_profiles.json
```

或先保存分析报告：

```text
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
rflysim.com/docs/selection_v21_feedback_profile_report.md
```

### 6.2 上下文分桶

反馈不应该全局混在一起，而是按任务上下文聚合。

建议分桶字段：

| 字段 | 分桶方式 |
| --- | --- |
| design_purpose | 0-8 原设计目的 |
| total_weight | light / medium / heavy / extreme |
| hover_time | short / normal / long / extreme |
| altitude | low / medium / high |
| copter_type | 3:1 / 4:1 / 6:1 / 8:1 / coaxial |
| source | profile / user / smart_suggest / ai |

示例 bucket：

```text
cargo/heavy/normal/low/4:1
```

### 6.3 反馈向量

每次反馈转成一个“倾向修正向量”。

示例：

| 反馈 | endurance | payload | efficiency | safety | lightweight |
| --- | ---: | ---: | ---: | ---: | ---: |
| 更想要长续航 | +1 | 0 | +0.3 | 0 | -0.2 |
| 更想要大载重 | 0 | +1 | 0 | +0.2 | -0.3 |
| 更想要保守安全 | 0 | +0.2 | 0 | +1 | -0.2 |
| 更想要轻量 | 0 | 0 | +0.2 | 0 | +1 |
| 结果太激进 | 0 | 0 | 0 | +1 | -0.2 |
| 首选不合理 | 降低当前主导项，提升用户指定项 | | | | |

显式反馈权重高，隐式反馈权重低。

### 6.4 聚合方法

第一版建议使用可解释的指数滑动平均，不直接上机器学习。

对每个 bucket 保存：

```json
{
  "bucket": "cargo/heavy/normal/low/4:1",
  "sample_count": 42,
  "positive_count": 31,
  "negative_count": 6,
  "avg_levels": {
    "endurance": 0.45,
    "payload": 0.82,
    "efficiency": 0.30,
    "safety": 0.70,
    "lightweight": 0.18
  },
  "updated_at": "2026-06-08"
}
```

动态推荐倾向生成：

```text
base = 当前 design purpose 的默认 profile
rule = 规则版 smart_suggest
learned = 对应 bucket 的反馈均值
confidence = min(max_alpha, sample_count / (sample_count + k) * positive_ratio_quality)

final = normalize((1 - confidence) * rule + confidence * learned)
```

建议默认参数：

```text
k = 30
max_alpha = 0.35
```

含义：

- 样本少时，反馈几乎不影响推荐；
- 样本多且正反馈稳定时，反馈最多影响 35%；
- 规则和原 profile 仍然保底；
- 反馈永远不控制硬约束。

### 6.5 Profile 更新方式

建议分两层：

1. 动态推荐倾向：
   - 直接给 AI/任务推荐倾向使用；
   - 可以较快迭代；
   - 仍可被用户手动覆盖。

2. 静态 profile 调整：
   - 只通过离线报告提出建议；
   - 人工审核后再改 `selection_profiles.json`；
   - 需要跑阶段 6/7 的固定评估用例。

## 7. 前端交互建议

### 7.1 最小反馈入口

推荐结果出来后，在推荐倾向面板或 AI 助手里显示：

```text
这组推荐有用吗？
[有用] [不合适]
```

点“不合适”后显示原因：

```text
[想要更长续航] [想要更大载重] [想要更保守] [想要更轻] [首选不合理]
```

避免一开始就弹大表单。

### 7.2 任务快捷按钮

在 AI 助手或推荐倾向面板里增加快捷按钮：

```text
[更保守] [更长续航] [更大载荷] [更轻量]
```

这些按钮本质上就是离散档位的快速调整，同时也可以作为反馈信号。

### 7.3 结果解释

先不改原表格结构，在 AI 助手里提供：

```text
解释当前结果
```

解释内容基于 V2 已计算的候选指标，不需要调用大模型也能生成。

## 8. 后端与工具建议

建议新增：

```text
rflysim.com/php/SelectionV2Feedback.php
rflysim.com/tools/analyze_selection_v2_feedback.py
rflysim.com/docs/selection_v21_feedback_profile_report.md
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

`SelectionV2Feedback.php`：

- 接收 AJAX feedback；
- 校验 event、tags、mission、preference；
- 写入 JSONL；
- PHP 5.5 兼容；
- 不依赖新数据库。

`analyze_selection_v2_feedback.py`：

- 读取 `selection_v2_feedback.log`；
- 按 bucket 聚合；
- 输出 profile_delta 建议；
- 输出异常反馈列表；
- 输出是否建议更新默认 profile。

## 9. 风险与控制

| 风险 | 控制 |
| --- | --- |
| 少量反馈带偏推荐 | 样本阈值、confidence 上限、人工审核 |
| 恶意反馈污染 | 内部灰度先收集、异常频率过滤 |
| 用户误以为反馈改安全 | 页面明确“只影响排序，不影响安全约束” |
| 反馈引入隐私问题 | 不存个人身份，不长期存原始 IP |
| 动态推荐不可解释 | 使用分桶均值和报告，不直接黑箱 ML |
| 新 profile 退化 | 每次静态 profile 更新前跑固定评估集 |

## 10. 推荐实施结论

V2.1 最合适的路线是：

```text
任务理解卡片
  + 离散推荐倾向
  + 轻量反馈按钮
  + 反馈日志
  + 离线 profile_delta 分析
  + 动态 smart_suggest 修正
```

不建议第一步就让反馈自动改 `selection_profiles.json`。更稳妥的做法是先让反馈影响 AI/任务推荐的初始倾向，积累足够证据后再人工更新静态 profile。
