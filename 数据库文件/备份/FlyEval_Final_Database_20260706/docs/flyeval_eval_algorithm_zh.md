# FlyEval 评估页面输出参数与算法说明

本文说明当前正式评估页面 `flyeval_new/eval.html` 中各输出参数的来源、计算公式和估算口径。本文对应当前代码版本，不描述原版正向页面 `index.html` 的算法。

## 1. 对应代码和数据

| 类型 | 路径或对象 | 用途 |
| --- | --- | --- |
| 页面入口 | `flyeval_new/eval.html` | 展示输入框、基本信息、详细信息、控制模型、新闻与文档。 |
| 前端逻辑 | `flyeval_new/js/endurance-eval.js` | 读取输入、调用接口、把 JSON 字段填入页面输出。 |
| 后端接口 | `flyeval_new/php/EnduranceEval.php` | 完成评估计算，是本文公式的主来源。 |
| MySQL 表 | `remodel_uavprop10k_test` | 提供整理后的电机-螺旋桨-电压组合基础参数。 |
| CSV 曲线 | `flyeval_new/data/UAVProp-10K.imputed_backup_clean.csv` | 提供补齐后的厂商测试点，用于转速、电流、扭矩、油门等插值。 |
| 电池模型 | `EnduranceEval.php::ee_battery_profile()` | 内置四类电池模型；最终包中另有 `data/flyeval_battery_model_profiles.csv` 用于归档。 |

评估页查询 `remodel_uavprop10k_test` 时，按用户选择的 `MotorBrand`、`MotorModel`、`VoltageV`、`PropModel` 精确匹配一条动力组合记录。

主要使用的 SQL 字段：

| 字段 | 含义 |
| --- | --- |
| `MotorBrand`、`MotorModel`、`PropModel`、`VoltageV` | 动力组合标识。 |
| `PropDiaInch`、`MotorKV` | 螺旋桨直径和电机 KV，用于转速、惯量和最大推力修正。 |
| `MaxThrustKg`、`MaxCurrent`、`MaxSpeed` | 单组合最大拉力、最大电流和最大转速。 |
| `MassMotPropESC` | 单套电机+桨+电调组合质量。 |
| `tKgiAp2`、`tKgiAp1`、`tKgiAp0` | 拉力到电流的二次拟合系数。 |
| `RecESC`、`truCoef` | 推荐电调和推力修正系数。 |

CSV 主要使用字段：电机型号、电压、螺旋桨、拉力、转速、电流、功率、油门点、扭矩、电阻、桨直径、螺距、桨叶数，以及油门点/扭矩的补全来源标记。

## 2. 输入预处理

### 2.1 构型和电机数量

页面构型映射为：

| 构型 | 轴数 | 每轴桨数 | 共轴效率 |
| --- | ---: | ---: | ---: |
| `TRI` | 3 | 1 | 1.0 |
| `QUAD` | 4 | 1 | 1.0 |
| `HEXA` | 6 | 1 | 1.0 |
| `OCTO` | 8 | 1 | 1.0 |
| `Y6A` | 3 | 2 | 0.8 |
| `OCTO_QUAD` | 4 | 2 | 0.8 |

电机数：

```text
num_motors = axes * props_per_axis
```

### 2.2 重量模式

动力系统总质量：

```text
power_combo_mass_total = MassMotPropESC * num_motors * power_combo_factor
power_combo_factor = 1.05, 单桨构型
power_combo_factor = 1.10, 共轴构型
```

电池质量：

```text
如果用户填写电池重量：
    battery_mass = 用户输入值
否则：
    battery_mass = 电池容量Ah * 标称总电压 / 能量密度Whkg
```

整机重量按重量类型换算：

```text
整机重量模式：
    total_weight = 输入重量

负载重量模式：
    total_weight = (输入负载 + power_combo_mass_total + battery_mass) / 0.84
    其中 16% 作为机架和结构质量估计

机架+负载重量模式：
    total_weight = 输入机架+负载重量 + power_combo_mass_total + battery_mass
```

### 2.3 电池模型

当前内置模型：

| 类型 | 标称单芯电压 | 计算单芯电压 | 满电单芯电压 | 截止单芯电压 | 能量密度 | 持续倍率 | 参考容量 | 单芯内阻 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 普通 LiPo | 3.7 V | 3.85 V | 4.2 V | 3.5 V | 182.1 Wh/kg | 25 C | 28 Ah | 0 mΩ |
| LiHV | 3.95 V | 4.05 V | 4.45 V | 3.0 V | 280 Wh/kg | 5 C | 22 Ah | 0 mΩ |
| 三元锂 | 3.6 V | 3.6 V | 4.2 V | 2.5 V | 230 Wh/kg | 10.7 C | 4.2 Ah | 16 mΩ |
| LFP | 3.3 V | 3.25 V | 3.6 V | 2.0 V | 112.9 Wh/kg | 20 C | 2.6 Ah | 10 mΩ |

总电压：

```text
battery_voltage_nominal = S * nominal_cell_v
battery_voltage_calc = S * calc_cell_v
battery_voltage_db = S * 4.0
```

负载电压：

```text
pack_resistance = 单芯内阻模型或倍率经验模型换算到整包
voltage_under_load = max(S * cutoff_cell_v, battery_voltage_calc - current * pack_resistance)
```

## 3. 关键中间模型

### 3.1 空气密度

`ee_air_density(altitude, temperature)` 使用经验大气模型：

```text
rho = 1.293 * 273 / (273 + temperature) * pressure / 0.1013
pressure = exp(5.25885 * ln(288.15 - 0.0065 * altitude) - 18.2573) / 1000000
```

### 3.2 最大推力海拔和电压修正

`ee_corrected_max_thrust()` 用电机 KV、数据库最大转速、数据库最大拉力、空气密度和当前电池计算电压修正单桨最大拉力。

核心过程：

```text
Ke = 0.97 / MotorKV
Kn = (battery_voltage_db - Ke * MaxSpeed) / rho0 / MaxSpeed^2
解方程：active_voltage = Ke * n + rho * Kn * n^2
nmax1 = 修正后的最大转速
true_max_thrust = MaxThrustKg/1000 * (rho/rho0) * (nmax1/MaxSpeed)^2
```

如果 KV、转速、推力或电压不足，则退回数据库最大拉力。

### 3.3 悬停电流

单桨悬停拉力：

```text
hover_thrust = total_weight / num_motors / coaxial_eff
```

单电机悬停电流优先使用 `remodel_uavprop10k_test` 的二次拟合：

```text
single_current = hover_thrust^2 * tKgiAp2 + hover_thrust * tKgiAp1 + tKgiAp0
```

如果拟合系数无效，则用最大电流和拉力比例估计：

```text
gamma = hover_thrust / true_max_thrust
single_current = gamma^2 * (MaxCurrent * 修正项 - 0.6) + 0.6
```

然后按电压差修正：

```text
single_current = single_current * battery_voltage_db / battery_voltage_calc
total_current = single_current * num_motors + aux_current
```

如果 CSV 中有匹配曲线，则按悬停拉力插值覆盖单电机电流、转速、扭矩和油门点。

### 3.4 CSV 曲线插值和完整曲线判断

CSV 匹配条件：

- CSV 型号字段包含当前电机型号或品牌+型号。
- CSV 螺旋桨字段与当前螺旋桨型号互相包含。
- CSV 电压折算到 S 数后，与当前 S 数差距不超过 0.75S。

插值方法：按拉力从小到大排序，在相邻测试点之间线性插值 `rpm`、`torque_nm`、`throttle`、`current_a`、`power_w`、`resistance_mohm`。

完整原始曲线的判断条件：

- 匹配点数不少于 40。
- 每个点的拉力、转速、电流、功率、扭矩、油门点都大于 0。
- 扭矩来源为 `original`。
- 油门来源以 `original` 开头。

只有不满足完整曲线条件时，页面才提示“部分性能点缺少完整测试曲线，相关结果为估算值”。

### 3.5 预计重量范围

预计重量范围使用接口动作 `estimate_range`，目的是在正式计算前提示合理输入区间。

最大推荐总重：

```text
limit_by_thrust = max_total_thrust / 1.2
limit_by_current = 二分搜索：单电机悬停电流 <= MaxCurrent * 0.8
limit_by_throttle = 二分搜索：悬停油门 <= 80%
max_total_recommended = min(limit_by_thrust, limit_by_current, limit_by_throttle)
```

按重量类型换算页面显示范围：

```text
整机重量：
    min = power_combo_mass_total + battery_mass
    max = max_total_recommended

负载重量：
    min = 0
    max = max_total_recommended * 0.84 - power_combo_mass_total - battery_mass

机架+负载重量：
    min = (power_combo_mass_total + battery_mass) * 0.16 / 0.84
    max = max_total_recommended - power_combo_mass_total - battery_mass
```

## 4. 输出参数说明

### 4.1 基本信息

| 页面参数 | JSON 字段 | 方法 | 可靠性 |
| --- | --- | --- | --- |
| 悬停时间 | `basic_info.hover_time_min` | `battery_capacityAh * usable_ratio / hover_current_total * 60`。电流优先来自 CSV 插值，否则来自 SQL 二次拟合和经验修正。 | 较可靠。主要误差来自电池模型和真实整机工况。 |
| 剩余负载 | `basic_info.remaining_load_kg` | 先得 `max_total_recommended`，再按当前重量类型换算为输入重量余量：`max_input_recommended - input_weight`。 | 合理估算。受电池放电能力和机架真实重量影响。 |
| 最大起飞海拔 | `basic_info.max_altitude_km` | 在 0 到 9000 m 范围二分搜索，使 `0.81 * 修正最大总推力 >= total_weight` 的最高海拔。 | 粗估。只考虑空气密度和推力修正。 |
| 单程飞行距离 | `basic_info.range_km` | 扫描前飞倾角，计算速度、电流、可飞时间，取最大距离。 | 粗估。没有真实前飞气动和桨效数据。 |
| 最大前飞速度 | `basic_info.max_speed_ms` | 扫描前飞倾角，取满足推力约束时的最大速度。 | 粗估。依赖经验阻力模型。 |

进度条只是页面显示比例，不参与物理计算：

```text
hover_time_bar = hover_time / (hover_time + 21) * 100
load_bar = remaining_load / (remaining_load + 1) * 100
alt_bar = max_alt_m / (max_alt_m + 3000) * 100
range_bar = distance_m / (distance_m + 5000) * 100
speed_bar = speed / (speed + 10) * 100
```

### 4.2 详细信息：悬停性能

| 页面参数 | JSON 字段 | 方法 | 可靠性 |
| --- | --- | --- | --- |
| 悬停时间 | `hover_perf.time_min` | 与基本信息悬停时间相同。 | 较可靠。 |
| 油门百分比 | `hover_perf.throttle_pct` | CSV 有油门点时按拉力插值，并按电压比修正；否则由 `required_voltage / battery_voltage_calc * 100` 估算。 | 部分可靠。油门点缺失时为估算。 |
| 电调电流 | `hover_perf.motor_current_a` | 单电机悬停电流，CSV 插值优先，SQL 拟合次之。 | 较可靠。 |
| 电机转速 | `hover_perf.motor_rpm` | CSV 转速插值优先；否则 `nmax1 * sqrt(hover_thrust / true_max_thrust)`。 | 部分可靠。 |
| 电机输出功率 | `hover_perf.motor_power_w` | `hover_power_single = omega * hover_torque`；扭矩来自 CSV 插值，缺失时用 `battery_voltage_calc * single_current * 0.72 / omega` 估算；最终不超过单路电功率的 98%。 | 部分估算。受扭矩补全质量影响。 |
| 电池输出电压 | `hover_perf.battery_voltage_v` | `max(cutoff_voltage, battery_voltage_calc - hover_current_total * pack_resistance)`。 | 估算。电池模型为代表模型，不是具体电池实测曲线。 |
| 电池输出电流 | `hover_perf.battery_current_a` | `single_current * num_motors + aux_current`。 | 较可靠。附件电流由用户输入。 |
| 能量效率 | `hover_perf.efficiency_pct` | `hover_power_single * num_motors / (hover_batt_voltage * hover_current_total) * 100`，限制在 0 到 98%。 | 部分估算。机械功率依赖扭矩或扭矩估算。 |

### 4.3 详细信息：最大油门性能

| 页面参数 | JSON 字段 | 方法 | 可靠性 |
| --- | --- | --- | --- |
| 飞行时间 | `max_perf.time_min` | `battery_capacityAh * usable_ratio / max_current_total * 60`。 | 估算。最大油门不建议作为可持续工况。 |
| 总升力 | `max_perf.lift_n` | `max_total_thrust * g`。其中 `max_total_thrust = true_max_thrust * num_motors * truCoef * coaxial_eff`。 | 较可靠。基础最大推力来自整理库并做空气密度/电压修正。 |
| 电调电流 | `max_perf.motor_current_a` | `max(MaxCurrent, hover_current_single)`；若 CSV 最大点有电流，则用 CSV 最大点电流和悬停电流取大值。 | 较可靠。 |
| 电机转速 | `max_perf.motor_rpm` | CSV 最大测试点转速优先，否则使用修正最大转速 `nmax1`。 | 较可靠到估算。 |
| 电机输出功率 | `max_perf.motor_power_w` | `max_omega * max_torque`；最大点扭矩来自 CSV，缺失时用 `battery_voltage_calc * max_current_single * 0.75 / max_omega`；功率不超过单路电功率 98%。 | 部分估算。 |
| 电池输出电压 | `max_perf.battery_voltage_v` | 按最大总电流计算负载压降。 | 估算。 |
| 电池输出电流 | `max_perf.battery_current_a` | `max_current_single * num_motors + aux_current`。 | 较可靠。 |
| 能量效率 | `max_perf.efficiency_pct` | `max_power_single * num_motors / (max_batt_voltage * max_current_total) * 100`，限制在 0 到 98%。 | 部分估算。 |

### 4.4 详细信息：整体性能

| 页面参数 | JSON 字段 | 方法 | 可靠性 |
| --- | --- | --- | --- |
| 正常使用 | `overall_perf.normal_time_min` | 扫描 0.01 rad 到最大倾角，每个倾角计算前飞电流和飞行时间，取平均；无有效点时用 `hover_time * 0.92`。 | 粗估。 |
| 整机重量 | `overall_perf.total_weight_kg` | 按重量模式换算得到的 `total_weight`。 | 可靠，取决于用户输入。 |
| 剩余载重 | `overall_perf.remaining_load_kg` | 与基本信息剩余负载相同。 | 合理估算。 |
| 最大起飞海拔 | `overall_perf.max_altitude_km` | 与基本信息最大起飞海拔相同。 | 粗估。 |
| 最大倾斜角度 | `overall_perf.max_tilt_deg` | `acos(total_weight / stable_lift_kg)`，其中 `stable_lift_kg = max_total_thrust * 0.81`，结果限制在 0 到 45 度。 | 合理估算。 |
| 最大平飞速度 | `overall_perf.max_speed_ms` | 经验气动模型扫描倾角得到。 | 粗估。 |
| 单程飞行距离 | `overall_perf.range_km` | 经验气动模型扫描倾角得到。 | 粗估。 |
| 抗风等级 | `overall_perf.wind_level` | 取 `0.8 * max_speed_ms`，按蒲福风级阈值映射。 | 经验估算。 |

前飞速度和距离的经验模型：

```text
area = (frame_mm / 1000 / sqrt(2))^2 * 0.75
aero_shape = aero_coef * 0.6
cd(theta) = aero_shape * (1 - cos(theta)^3) + aero_shape * (1 - sin(theta)^3)
speed = sqrt(2 * total_weight * tan(theta) * g / cd(theta) / rho / area)
```

### 4.5 控制模型

| 页面参数 | JSON 字段 | 方法 | 可靠性 |
| --- | --- | --- | --- |
| 多旋翼总质量 `m` | `math_model.mass_kg` | `total_weight`。 | 可靠，取决于输入。 |
| 重力加速度 `g` | `math_model.g` | 常数 `9.80665`。 | 可靠。 |
| 转动惯量 `Jxx` | `math_model.jxx` | 按机架半径、动力系统臂端质量、机架质量、电池和载荷经验位置估算。 | 粗估。 |
| 转动惯量 `Jyy` | `math_model.jyy` | 当前假设横纵对称，`Jyy = Jxx`。 | 粗估。 |
| 转动惯量 `Jzz` | `math_model.jzz` | 按臂端动力质量、机臂、机身、电池、载荷绕 z 轴经验分布估算。 | 粗估。 |
| 机架半径 `d` | `math_model.d_m` | `frame_mm / 1000 / 2`；用户输入轴距优先，否则由桨直径估算。 | 输入优先，缺输入时估算。 |
| 单桨综合拉力系数 `Ct` | `math_model.ct` | `Ct = hover_thrust * g / hover_omega^2`。 | 依赖悬停转速，部分估算。 |
| 单桨综合力矩系数 `Cm` | `math_model.cm` | `Cm = hover_torque / hover_omega^2`。 | 依赖扭矩，部分估算。 |
| 电机曲线斜率 `CR` | `math_model.cr` | 当前简化为 `CR = max_omega / 1.2`。 | 估算，用于接近正向页面控制模型口径。 |
| 电机曲线偏置 `Wb` | `math_model.wb` | `Wb = hover_omega - CR * hover_sigma`，`hover_sigma` 优先取悬停油门百分比，否则用 `hover_omega / max_omega`。 | 估算。 |
| 电机螺旋桨转动惯量 `Jm` | `math_model.jm` | 先拆分 `MassMotPropESC` 为桨、电调、电机质量，再用经验半径估算旋转惯量。 | 粗估。 |
| 电机响应时间常数 `Tm` | `math_model.tm` | 用估算 `Jm`、KV、等效电阻、空载电流、`Cm` 和悬停转速计算一阶时间常数。 | 粗估。不是实测阶跃响应。 |
| 机身阻力系数 `Cd` | `math_model.cd` | 在 10 度倾角下用经验阻力模型输出 `0.5 * rho * area * Cdd`。 | 粗估。 |
| 机身阻尼力矩系数 `Cdm` | `math_model.cmd` | `Cdm = 0.01 / 0.073 * Cd`。 | 粗估。 |

惯量估算核心假设：

- `MassMotPropESC` 是单套动力组合总质量，先估算桨质量、电调质量，再得到电机质量。
- 桨质量按桨直径和桨叶数经验公式估算。
- 电调质量按电压和最大电流经验公式估算，并限制在组合质量的合理比例内。
- 电机外半径优先从型号中的定子尺寸解析；无法解析时按电机质量估算。
- 动力系统质量按臂端集中质量处理；电池和载荷按机体中心附近的经验位置处理。

`Jm` 公式：

```text
Jm = 0.25 * prop_weight * (prop_diameter_m * 0.53)^2
   + motor_weight * 0.35 * (motor_radius_m * 0.6)^2
```

`Tm` 公式：

```text
motor_resistance = CSV电阻 或 0.06 * battery_voltage_db / max_current_single
Ke = (no_load_voltage - no_load_current * motor_resistance) / (MotorKV * no_load_voltage)
Kt = 9.55 * Ke
KeRps = Ke * 60 / (2*pi)
Tm = 0.05 * Jm / (KeRps * Kt / motor_resistance + Cm * hover_omega)
```

## 5. 提示和告警

页面还会输出两类提示：

| 类型 | 触发条件 | 说明 |
| --- | --- | --- |
| 安全告警 | 推重比小于 1.2 | 建议减重或更换更大推力组合。 |
| 安全告警 | 单电机悬停电流超过最大电流 80% | 电流余量偏低。 |
| 安全告警 | 悬停油门超过 80% | 油门余量偏低。 |
| 提示 | 负载重量模式 | 页面自动估算机架和结构重量。 |
| 提示 | 整机重量小于或接近动力系统质量 | 输入重量可能不完整。 |
| 提示 | 未填写电池重量 | 使用电池类型能量密度估算电池重量。 |
| 提示 | 电池类型不是普通 LiPo | 按单芯电压折算动力测试结果。 |
| 提示 | 无完整原始 CSV 曲线 | 部分性能点缺少完整测试曲线，相关结果为估算值。 |

## 6. 新闻与文档

评估页底部“新闻与文档”是页面静态内容，不由 `EnduranceEval.php` 计算，也不依赖数据库。调整该区域时主要修改 `eval.html` 的页面结构和样式。

## 7. 维护注意事项

1. 评估页算法集中在 `flyeval_new/php/EnduranceEval.php`。修改公式后，应同步更新本文。
2. 页面显示字段在 `flyeval_new/js/endurance-eval.js::setResult()` 中绑定。新增或删除输出字段时，应同步更新本文的输出参数表。
3. CSV 是运行时直接读取的文件，不导入 MySQL。部署时必须确认 `flyeval_new/data/UAVProp-10K.imputed_backup_clean.csv` 存在。
4. 当前电池模型同时归档为 CSV，但运行时仍以 PHP 内置数组为准。若未来改为读取 CSV，需要更新部署文档和本文的数据源说明。
