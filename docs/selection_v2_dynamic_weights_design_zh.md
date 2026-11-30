# Selection V2 动态权重选型算法设计方案

## 1. 背景

当前 rflysim/FlyEval 平台已经处于对外使用状态，现有选型逻辑稳定，但核心算法仍以固定经验规则为主：

- 设计目的权重写死在 PHP 代码中；
- SQL 中直接写入筛选阈值和排序公式；
- 用户只能选择预设场景，不能调整偏好；
- AI 也无法根据任务描述动态改变推荐倾向；
- UAVProp-10K 数据接入后，候选库扩大，但排序算法仍是旧逻辑。

本方案目标不是重做页面，也不是立即替换线上算法，而是在保留原页面和旧算法回退能力的前提下，增加一个支持动态权重的 Selection V2 推荐路径。

## 2. 总体目标

Selection V2 的目标是：

```text
旧经验选型
  -> 可配置权重
  -> 用户可调偏好
  -> AI 可生成偏好
  -> 物理约束兜底
  -> 非线性多目标评分
  -> 结果多样性控制
```

上线原则：

1. 旧算法继续保留，默认不动。
2. 页面保持原样，新增功能折叠显示。
3. 新算法通过 URL 参数或内部开关启用。
4. 安全约束不能由权重覆盖。
5. 输出格式继续兼容旧前端表格。
6. 后续可扩展 Pareto、机器学习预测和 AI 动态权重。

## 3. 非目标

第一阶段不做以下事情：

- 不重构整个前端页面；
- 不改变现有结果表格列结构；
- 不让 AI 直接生成 SQL；
- 不让 AI 直接决定安全阈值；
- 不把 V2 立即设为默认线上算法；
- 不让机器学习模型直接替代物理约束。

## 4. 当前系统关系

当前前端：

- `rflysim.com/recalc.html`
- `rflysim.com/recalc_assistant.html`
- `rflysim.com/js/ajaxReCalc.js`

当前后端：

- `php/ReCalcReq.php`：线上旧算法，查询原 `remodel`
- `php/ReCalcReq_uavprop10k_test.php`：旧算法 + 新数据测试表
- `remodel`：原生产表
- `remodel_uavprop10k_stage`：UAVProp-10K 导入数据
- `remodel_uavprop10k_test`：原生产表 + UAVProp-10K 合并测试表

建议新增：

- `php/ReCalcReq_v2.php`
- `php/config/selection_profiles.json`
- `php/selection_v2_engine.php`
- `logs/selection_v2_YYYYMMDD.log`

## 5. 推荐架构

整体调用链：

```text
现有页面表单
    |
    | key + 可选 pref
    v
ajaxReCalc.js
    |
    +-- 默认 --------------------> ReCalcReq.php
    +-- ?uavprop10k_test=1 ------> ReCalcReq_uavprop10k_test.php
    +-- ?algo=v2 ----------------> AI 助手 + 动态权重面板 + ReCalcReq_v2.php
                                      |
                                      v
                              Selection V2 Engine
                                      |
                                      v
                              remodel_uavprop10k_test
```

统一新版入口：

```text
recalc.html?algo=v2
```

该入口同时包含：

- UAVProp-10K 合并测试数据；
- Selection V2 动态权重算法；
- 用户可调权重面板；
- 规则版智能建议权重；
- AI 选型助手浮窗。

旧的 `recalc_assistant.html` 不再作为独立测试页使用，应跳转到统一新版入口。

第一版建议仍用 PHP 实现 V2，以降低部署风险。后续如果要接 XGBoost、Pareto 或更复杂日志分析，可把核心算法迁到 Python，PHP 只做适配层。

## 6. 页面最小改动设计

页面主体保持不动：

- 机型选择不动；
- 重量类型不动；
- 总重输入不动；
- 悬停时间不动；
- 海拔不动；
- 设计目的不动；
- 数据库选择不动；
- 结果表格不动。

新增一个很小的入口：

```text
[推荐倾向]
```

位置建议：

- 放在“设计目的”旁边，或“数据库选择”旁边；
- 默认折叠；
- 不点击时页面几乎和原来一致。

展开后显示 5 组离散推荐倾向：

1. 续航时间：更偏向长悬停、长航时
2. 载荷能力：更偏向可带更多任务载荷
3. 能耗效率：更偏向低电流、低功耗组合
4. 安全余量：更偏向电流和推力留有余量
5. 整机轻量：更偏向较轻的动力组合

按钮：

- 恢复用途默认
- AI/任务推荐倾向
- 应用并计算

每组推荐倾向使用 5 个离散档位：

```text
不参与 / 低 / 中 / 高 / 优先
```

界面不直接让用户理解“数学权重”或百分比。前端只展示离散档位，内部再映射为 V2 可识别的数值权重，并明确这些设置只影响排序，基础安全约束仍由系统校验。

第一版“智能建议”可以先用规则实现，不必马上接大模型。

## 7. 前端传参设计

旧参数 `key` 保持不变：

```text
4:1,0,40,17,0,0,0,0
```

V2 新增可选参数 `pref`：

```json
{
  "source": "user",
  "profile": "aerial_photo",
  "weights": {
    "endurance": 0.40,
    "payload": 0.20,
    "efficiency": 0.15,
    "current_margin": 0.15,
    "lightweight": 0.10
  }
}
```

前端请求：

```javascript
data: {
  key: reStrSend,
  pref: JSON.stringify(selectionPreference)
}
```

兼容规则：

- 旧接口忽略 `pref`；
- V2 接口读取 `pref`；
- 没有 `pref` 时，V2 根据设计目的加载默认 profile；
- `pref` 格式错误时，V2 回退默认 profile。

## 8. 动态权重模型

最终权重由三层组成：

```text
最终权重 = 默认 profile + AI 建议 + 用户手动覆盖
```

优先级：

1. 用户手动调节最高；
2. AI 建议居中；
3. 默认 profile 兜底。

注意：

安全约束不进入权重竞争。比如最大电流、最低推重比、最大推力、海拔修正等必须先通过物理校核。

## 9. 权重维度

建议内部完整维度：

| 字段 | 含义 |
| --- | --- |
| `endurance` | 续航/悬停时间偏好 |
| `payload` | 可用载重偏好 |
| `efficiency` | 力效/低功耗偏好 |
| `current_margin` | 电流安全裕度偏好 |
| `thrust_margin` | 推力裕度偏好 |
| `lightweight` | 动力系统轻量化偏好 |
| `voltage_conservative` | 对过高电压的保守惩罚 |

前端第一版不必全展示，只展示：

- 续航
- 载重
- 效率
- 安全
- 轻量化

其中“安全”可以同时映射到 `current_margin` 和 `thrust_margin`。

## 10. 权重配置文件

建议新增：

```text
rflysim.com/php/config/selection_profiles.json
```

示例：

```json
{
  "aerial_photo": {
    "label": "航拍",
    "weights": {
      "endurance": 0.35,
      "payload": 0.15,
      "efficiency": 0.20,
      "current_margin": 0.15,
      "thrust_margin": 0.10,
      "lightweight": 0.05
    }
  },
  "plant_protection": {
    "label": "植保",
    "weights": {
      "payload": 0.40,
      "endurance": 0.25,
      "current_margin": 0.15,
      "efficiency": 0.10,
      "thrust_margin": 0.10
    }
  }
}
```

旧设计目的 index 到 profile 的映射：

| 旧 index | 设计目的 | V2 profile |
| --- | --- | --- |
| 0 | 悬停 | hover |
| 1 | 载重 | payload |
| 2 | 特技 | stunt |
| 3 | 航拍 | aerial_photo |
| 4 | 高速 | high_speed |
| 5 | 植保 | plant_protection |
| 6 | 货运 | cargo |
| 7 | 巡检 | inspection |
| 8 | 侦查 | reconnaissance |

## 11. AI 动态权重设计

AI 只负责输出结构化偏好，不负责最终安全判断。

AI 输出格式：

```json
{
  "profile": "plant_protection",
  "weights": {
    "payload": 0.42,
    "endurance": 0.25,
    "current_margin": 0.15,
    "efficiency": 0.10,
    "thrust_margin": 0.08
  },
  "reason": "用户强调载药量，同时希望续航不要太低，因此提高载重和续航权重。"
}
```

后端必须做校验：

- 只接受白名单字段；
- 负数裁剪为 0；
- 超出范围裁剪；
- 总和为 0 时回退默认；
- 归一化到总和为 1；
- 记录权重来源和最终权重。

第一版可以先用规则模拟 AI：

- 设计目的为植保/载重：提高 `payload`；
- 用户输入续航很高：提高 `endurance`；
- 海拔较高：提高 `current_margin` 和 `thrust_margin`；
- 总重较小：提高 `lightweight` 和 `efficiency`。

## 12. V2 算法流程

### 12.1 解析需求

从旧 `key` 中解析：

- 轴数；
- 单桨/双桨；
- 总重；
- 续航时间；
- 海拔；
- 设计目的；
- 数据源选择。

### 12.2 生成候选

先用 SQL 做粗筛，保证速度：

- 最大推力接近需求；
- 电流、转速、质量为正；
- 桨径和电压处在合理范围；
- 候选数量控制在 50 到 300 条。

### 12.3 物理反算

逐条候选计算：

- 空气密度；
- 海拔修正最大推力；
- 悬停单轴推力；
- 悬停电流；
- 总电流；
- 动力系统质量；
- 电池容量估算；
- 预计悬停时间；
- 可用载荷；
- 推重比；
- 电流裕度；
- 力效；
- 电压和 C 数合理性。

### 12.4 硬约束筛选

硬约束优先于评分：

- 最大推力满足需求；
- 悬停电流小于安全上限；
- 剩余载荷不为负；
- 电池容量不离谱；
- 推力裕度不低于最低安全线。

建议默认：

- `current_usage_max = 0.8`
- `thrust_ratio_min = 1.2`
- `thrust_ratio_max = 2.5` 可先作为软惩罚
- `battery_usage = 0.8`

### 12.5 非线性评分

不要简单“越大越好”。推荐逻辑：

- 不满足需求时快速降分；
- 刚好满足或适度超额得高分；
- 过度设计扣分；
- 电流太接近额定值扣分；
- 推重比太低或太高都扣分；
- 过高电压在有替代方案时扣分。

总分：

```text
Score =
  w_endurance * S_endurance
  + w_payload * S_payload
  + w_efficiency * S_efficiency
  + w_current_margin * S_current_margin
  + w_thrust_margin * S_thrust_margin
  + w_lightweight * S_lightweight
  + penalties
```

### 12.6 多样性控制

前 8 个推荐不应全是同一类。

建议规则：

- 同一品牌最多 3 个；
- 同一电机系列最多 2 个；
- 同一电压档最多 3 个；
- 有条件时保留轻量方案、高安全裕度方案、高效率方案。

### 12.7 输出格式

第一版保持旧格式：

```text
;warning;error;电机,电调,螺旋桨,电池,轴距,续航,余载,总重;...
```

不要第一版就改表格列。解释信息可以先写日志，后续再加详情面板。

## 13. 日志设计

V2 每次请求建议记录：

- 时间；
- 输入 key；
- 原始 pref；
- 最终权重；
- 权重来源；
- 候选数量；
- 约束筛选后数量；
- Top 结果；
- 运行耗时；
- 是否触发回退。

第一版可用文件日志：

```text
rflysim.com/logs/selection_v2_YYYYMMDD.log
```

后续再建数据库表：

```text
selection_v2_log
```

## 14. 上线与回退

接口模式：

- 默认：`ReCalcReq.php`
- 新数据旧算法：`?uavprop10k_test=1`
- V2：`?algo=v2`

回退方式：

- 去掉 `?algo=v2` 即回到旧算法；
- `ReCalcReq.php` 不修改；
- V2 不直接操作生产 `remodel`；
- V2 先使用 `remodel_uavprop10k_test`。

## 15. 推荐实施结论

第一版 V2 最适合采用：

```text
数据库粗筛
+ 物理反算
+ 硬安全约束
+ 动态权重非线性评分
+ Top-K 多样性控制
```

不建议第一步就上 ML 直接推荐。ML 可以作为 V2.1 用于电流/功率预测补强；最终推荐仍应由物理规则和安全约束兜底。
