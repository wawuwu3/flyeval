# FlyEval 设计页面逆向选型算法说明

本文说明当前正式设计页面 `flyeval_new/design.html` 的逆向选型算法。该页面已经集成 AI 选型助手，但最终推荐仍由后端 `selection_v2_engine.php` 在数据库中遍历候选组合、计算指标、按偏好评分并排序得到。

历史算法设计文档可参考 `selection_v2_dynamic_weights_design_zh.md`，但该历史文档包含早期灰度入口和旧路径描述。当前正式部署和维护以本文、`design.html`、`ReCalcReq_v2.php`、`selection_v2_engine.php` 为准。

## 1. 对应代码和数据

| 类型 | 路径或对象 | 用途 |
| --- | --- | --- |
| 页面入口 | `flyeval_new/design.html` | 新逆向设计页面，正式导航只显示“设计”。 |
| 前端选型逻辑 | `flyeval_new/js/ajaxReCalc.js` | 收集需求输入和偏好权重，调用后端接口并填充推荐表。 |
| 后端入口 | `flyeval_new/php/ReCalcReq_v2.php` | 校验 AJAX 请求，调用 `selection_v2_run()`。 |
| 核心算法 | `flyeval_new/php/selection_v2_engine.php` | 候选遍历、性能估算、约束判断、评分排序。 |
| 偏好配置 | `flyeval_new/php/selection_v2_preferences.php` | 加载 profile、合并用户/AI 权重并归一化。 |
| 权重文件 | `flyeval_new/php/config/selection_profiles.json` | 不同任务类型的默认评分权重。 |
| 默认配置 | `flyeval_new/php/config/selection_v2_defaults.json` | 硬约束、候选数量、多样性约束、允许权重字段。 |
| 数据表 | `remodel_uavprop10k_test` | 当前正式逆向设计候选库。 |

当前算法只查询 `remodel_uavprop10k_test`。页面中的数据库选择字段会被传入接口，但当前核心算法没有按该字段切换其他表。

## 2. 输入接口

前端在 `ajaxReCalc.js::ReCalc()` 中拼接 `key`：

```text
key = 机型,重量类型,重量,悬停时间,飞行海拔,设计目的,电池类型,数据库选择,速度
```

后端解析为：

| 字段 | 代码字段 | 说明 |
| --- | --- | --- |
| 机型 | `axes`、`props_per_axis` | 例如 `4:1` 表示四轴单桨，`3:2` 表示三轴六桨。 |
| 重量类型 | `weight_mode` | 0 整机重量，1 负载重量，2 机架+负载重量。 |
| 重量 | `total_weight` | 根据重量类型解释。 |
| 悬停时间 | `hover_time` | 目标悬停时间，单位 min。 |
| 飞行海拔 | `altitude` | 预计飞行海拔，单位 m。 |
| 设计目的 | `design_purpose` | 悬停、载重、机动、航拍、高速、植保、货运、巡检、侦查等。 |
| 电池类型 | `battery_type` | 当前核心算法解析但未实际改变计算；电池能量密度固定为 140 Wh/kg。 |
| 数据库选择 | `data_select` | 当前核心算法解析但未切换表。 |
| 速度 | `speed` | 目标前飞速度，单位 m/s；为 0 时不作为约束。 |

如果用户打开 AI 选型助手，AI 或本地规则会把自然语言转成上述页面输入和偏好等级。AI 不直接绕过后端算法，也不能修改硬约束。

## 3. 偏好权重

### 3.1 默认 profile

`selection_v2_defaults.json` 将设计目的映射到 profile：

| 设计目的索引 | profile |
| ---: | --- |
| 0 | `hover` |
| 1 | `payload` |
| 2 | `stunt` |
| 3 | `aerial_photo` |
| 4 | `high_speed` |
| 5 | `plant_protection` |
| 6 | `cargo` |
| 7 | `inspection` |
| 8 | `reconnaissance` |

每个 profile 在 `selection_profiles.json` 中定义以下维度权重：

```text
endurance, payload, efficiency, current_margin,
thrust_margin, lightweight, voltage_conservative, speed
```

### 3.2 用户和 AI 偏好

前端可调偏好包括：

| UI 偏好 | 后端权重字段 |
| --- | --- |
| 续航 | `endurance` |
| 载重 | `payload` |
| 效率 | `efficiency` |
| 安全 | `current_margin` 60% + `thrust_margin` 40% |
| 轻量 | `lightweight` |

如果速度目标较高或设计目的为高速前飞，前端会给 `speed` 额外权重。后端收到 `pref` JSON 后会校验允许字段、限制权重范围到 0 到 1，并归一化，使所有权重和为 1。

硬约束来自 `selection_v2_defaults.json`：

| 参数 | 默认值 | 含义 |
| --- | ---: | --- |
| `current_usage_max` | 0.8 | 悬停单电机电流不超过最大电流 80%。 |
| `thrust_ratio_min` | 1.2 | 总最大推力与整机重量比不低于 1.2。 |
| `visible_top_k` | 8 | 最终页面显示 Top 8。 |
| `same_brand_max` | 3 | Top 结果同品牌最多 3 个。 |
| `same_motor_family_max` | 2 | 同电机系列最多 2 个。 |
| `same_voltage_band_max` | 3 | 同电压档最多 3 个。 |

## 4. 候选库和基础筛选

核心 SQL：

```sql
select * from remodel_uavprop10k_test
where CAST(MaxCurrent AS DECIMAL(18,6)) > 0
  and CAST(MaxSpeed AS DECIMAL(18,6)) > 0
  and CAST(MaxThrustKg AS DECIMAL(18,6)) > 0
  and CAST(MassMotPropESC AS DECIMAL(18,6)) > 0
```

进入候选计算后，还会要求：

- `VoltageV > 0`
- `PropDiaInch > 0`
- `truCoef > 0`
- 空气密度修正后的单桨最大推力有效
- 悬停电流可计算
- 电池可用质量和容量有效

## 5. 候选性能计算

### 5.1 空气密度和最大推力修正

设计页没有空气温度输入，因此温度按海拔经验估算：

```text
temperature = 25 - 6 * altitude / 1000
```

空气密度和最大推力修正与评估页相近：

```text
Ke = 0.97 / MotorKV
Kn = (VoltageV * 4.0 - Ke * MaxSpeed) / rho0 / MaxSpeed^2
解方程：VoltageV * 4.0 = Ke * n + rho * Kn * n^2
true_max_thrust = MaxThrustKg/1000 * (rho/rho0) * (nmax1/MaxSpeed)^2
```

### 5.2 设计目的转为悬停拉力系数

`selection_v2_design_weights()` 先把设计目的转成三类旧口径权重：

```text
hv_weight      = 续航/悬停权重
payload_weight = 载重权重
move_weight    = 机动权重
```

再计算悬停拉力系数：

```text
hv_thr = hv_weight * 0.47 + move_weight * 0.2 + payload_weight * 0.75
```

如果结果无效，使用 `0.47` 兜底。

### 5.3 重量和悬停拉力

单桨构型：

```text
req_max_thrust = input_weight / num_motors / hv_thr
tru_hover_thrust = input_weight / num_motors
```

共轴构型：

```text
req_max_thrust = input_weight / num_motors / hv_thr / 0.8
tru_hover_thrust = input_weight / num_motors / 0.8
```

当重量类型为“负载重量”或“机架+负载重量”时，算法会根据候选最大推力反推该候选能承担的整机重量：

```text
candidate_hover_thrust = true_max_thrust * hv_thr
actual_total_weight = candidate_hover_thrust * num_motors * truCoef * coaxial_eff
candidate_req_max_thrust = true_max_thrust
```

### 5.4 悬停电流

优先使用 `tKgiAp2/tKgiAp1/tKgiAp0` 二次拟合：

```text
single_current = hover_thrust^2 * tKgiAp2 + hover_thrust * tKgiAp1 + tKgiAp0
```

若拟合系数无效，用最大电流和拉力比例估计。总电流：

```text
hover_current_total = single_current * num_motors + 0.6
```

其中 0.6 A 是固定附件电流估计。

### 5.5 电池容量和剩余载重

当前设计页核心算法固定使用：

```text
pow_den = 140 Wh/kg
usable_ratio = 0.9
nominal_voltage = VoltageV * 4.0
```

达到目标悬停时间所需容量：

```text
min_mah = hover_time / 60 * hover_current_total * 1000 / 0.9
```

按重量类型计算可用电池质量和容量：

```text
整机重量：
    battery_mass_available = 0.84 * actual_total_weight - power_mass_total
    max_mah = battery_mass_available * 140 / VoltageV / 4.0 * 1000
    chose_mah = min_mah
    free_load = battery_mass_available - 电池质量

负载重量：
    battery_mass_available = 0.84 * actual_total_weight - power_mass_total - input_load
    max_mah = battery_mass_available * 140 / VoltageV / 4.0 * 1000
    chose_mah = max_mah
    free_load = input_load

机架+负载重量：
    battery_mass_available = actual_total_weight - power_mass_total - input_frame_load
    max_mah = battery_mass_available * 140 / VoltageV / 4.0 * 1000
    chose_mah = max_mah
    free_load = 0.84 * actual_total_weight - power_mass_total - battery_mass_selected
```

容量取整规则：

```text
小于 10000 mAh：按 100 mAh 取整
大于等于 10000 mAh：按 1000 mAh 取整
```

电池 C 数：

```text
chose_ic = (0.5 + MaxCurrent * num_motors) * 3 / chose_mah * 1000
下限 10C，并按 5C 档位向上取整
```

最终电池字符串：

```text
LiPo {S}S-{S*3.7}V-{C}C-{mAh}mAh
```

注意：这里输出固定为 LiPo 字符串，当前核心算法没有按页面电池类型切换能量密度、电压和放电模型。

### 5.6 前飞速度估算

算法按桨直径估算机架轴距：

```text
theta = 2*pi / axes
rmax = prop_size * 1.133 * 0.0254 * 1000 / 2
dframe = (1 + 1/sin(theta/2)) * rmax * 2 - prop_size * 0.0254 * 1000
```

前飞速度用经验阻力模型扫描倾角：

```text
max_pitch = min(acos(1/thrust_ratio), 45deg)
area = (frame_m / 1.414)^2 * 0.75
drag_shape = 2.1
cd(angle) = drag_shape * (1 - cos(angle)^3) + drag_shape * (1 - sin(angle)^3)
v = sqrt(2 * total_weight * tan(angle) * g / cd / rho / area)
```

取扫描中的最大速度。

## 6. 评分模型

每个候选会得到以下分项分数：

| 分项 | 方法 |
| --- | --- |
| `endurance` | 目标达成评分。未达目标按 `(actual/target)^2`，达到 1.0 到 1.3 倍目标记 1，超过 1.3 倍后指数衰减。 |
| `payload` | 与续航同一目标达成评分函数，目标载重按重量类型定义。 |
| `efficiency` | `hover_eff / 12` 后限制在 0 到 1。`hover_eff` 为克/瓦口径。 |
| `current_margin` | 电流使用率小于等于 50% 得 1，50% 到 80% 线性下降，超过 80% 得 0。 |
| `thrust_margin` | 推重比小于 1.2 线性低分，1.2 到 1.8 得 1，过大后逐步降分。 |
| `lightweight` | `1 - (power_mass_total / actual_total_weight) / 0.25` 后限制在 0 到 1。 |
| `voltage_conservative` | 6S 以内得高分，超过 6S 后按 `(S-6)/20` 降分。 |
| `speed` | 若无速度目标得 1；否则 `actual_speed / target_speed`，达到目标得 1。 |

总分：

```text
score = sum(normalized_weight[key] * score_component[key])
```

硬约束判断：

```text
max_thrust_ok = true_max_thrust >= candidate_req_max_thrust
current_ok = current_usage <= current_usage_max
battery_fit_ok = 整机重量模式下 min_mah <= max_mah * 1.05；其他模式下 battery_mass_available > 0
hover_ok = hover_time_fin >= target_hover_time * 0.98
thrust_min_ok = thrust_ratio >= thrust_ratio_min
speed_ok = 无速度目标 或 forward_speed >= target_speed * 0.98
full_match = 上述条件全部成立
```

如果不是完整满足项，候选仍可进入备选，但会扣分：

```text
非 full_match：score -= 0.35
最大推力不足：score -= 0.30
电流超限：score -= 0.20
速度不足：score -= 0.25
```

## 7. 排序和多样性

算法先把候选分为：

- `full`：满足全部硬约束。
- `partial`：可计算但存在约束不满足。

如果存在 `full`，只在 `full` 中排序；如果没有 `full`，使用 `partial`，并返回 warning `33`。

排序规则：

```text
按 score 从高到低排序
```

最终 Top 结果再经过多样性控制：

| 限制 | 默认值 |
| --- | ---: |
| 同品牌最多 | 3 |
| 同电机系列最多 | 2 |
| 同电压档最多 | 3 |
| 显示数量 | 8 |

如果多样性筛选后不足 8 条，会从排序列表中补足。

## 8. 页面输出字段

后端每个推荐候选按逗号拼成一行：

```text
MotorBrand MotorModel,
RecESC,
PropModel,
ChoseBatt,
Dframe mm,
hvTimeFin min.,
freeLoadFin kg,
forwardSpeed m/s,
TotWei kg
```

页面表格对应：

| 页面列 | 来源字段 | 方法 |
| --- | --- | --- |
| 电机型号 | `MotorBrand + MotorModel` | 来自 `remodel_uavprop10k_test`。 |
| 电调型号 | `RecESC` | 来自 `remodel_uavprop10k_test`。 |
| 桨型号 | `PropModel` | 来自 `remodel_uavprop10k_test`。 |
| 电池型号 | `ChoseBatt` | 算法按 S 数、C 数和容量生成的建议字符串。 |
| 机架轴距 | `Dframe` | 按桨直径和轴数估算，并按 10 mm 或 100 mm 取整。 |
| 悬停时间 | `hvTimeFin` | `chose_mah * 0.9 / 1000 / hover_current_total * 60`。 |
| 可用负载/剩余载重 | `freeLoadFin` | 按重量类型计算。 |
| 飞行速度 | `forwardSpeed` | 经验气动模型估算。 |
| 整机重量 | `TotWei` | 当前候选对应的整机总重。 |

## 9. AI 选型助手和核心算法的关系

AI 选型助手只做两件事：

1. 把自然语言需求解析为页面输入，例如机型、重量、续航、速度、海拔、设计目的。
2. 给出偏好等级，例如更重视续航、载重、安全或轻量。

后端最终仍执行同一套 `selection_v2_run(key, pref)`：

```text
需求输入 + 偏好权重
-> 遍历 remodel_uavprop10k_test
-> 物理约束和性能估算
-> 多目标评分
-> 多样性筛选
-> 输出 Top 推荐
```

因此 AI 不直接决定某个电机或螺旋桨，也不能让候选跳过最大电流、推重比、续航和速度等约束。

## 10. 当前算法限制

1. 当前核心算法固定电池能量密度为 140 Wh/kg，电池类型输入没有真正改变电池模型。
2. `data_select` 当前不切换数据库，正式候选表固定为 `remodel_uavprop10k_test`。
3. 前飞速度和机架轴距为经验估算，不是风洞或飞行实测。
4. 选型页没有读取补齐 CSV 曲线；补齐 CSV 当前主要用于评估页输出更完整的性能和控制模型。
5. 输出的推荐电池是规格建议字符串，不是实际电池数据库中的具体商品型号。

## 11. 维护注意事项

1. 修改推荐排序或分数，应优先改 `selection_v2_engine.php` 和 `selection_profiles.json`，并同步更新本文。
2. 修改硬约束，应改 `selection_v2_defaults.json`，并重新跑典型输入用例。
3. 如果未来让设计页也使用补齐 CSV 或新电池模型，应明确更新“候选性能计算”和“当前算法限制”两节。
4. 如果 AI 选型助手新增可控制的字段，必须确认这些字段最终进入 `key` 或 `pref`，否则不会影响后端推荐结果。
