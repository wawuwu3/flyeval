# Selection V2 正逆向续航与悬停曲线一致性修复

## 1. 文档信息

- 实施日期：2026-07-25
- 适用范围：`master` 根目录逆向设计与正向评估页面
- 逆向入口：`recalc.html`、`php/ReCalcReq_v2.php`
- 正向入口：`index.html`、`php/EnduranceEval.php`
- 实施状态：已完成，并已同步到本地 WAMP 验证

本文记录以下两个关联问题的现象、根因、实现方式和验收结果：

1. 逆向推荐续航接近期望的 `17 min`，双击进入首页后续航偏差变大。
2. 首页整机油门-拉力曲线与 `mg` 水平线的交点和橙色悬停点不一致。

## 2. 问题表现

### 2.1 逆向与首页续航不一致

逆向设计会按目标续航选择电池容量。例如逆向结果显示约 `16.9~17.0 min`，但进入首页重新计算后，部分实测组合只能得到约 `16.4 min`。

这不是前端显示精度问题。两端实际使用了不同的悬停电流：

- 逆向 Selection V2 使用 `remodel_uavprop10k_test` 中的电流拟合多项式。
- 首页发现 UAVProp 实测曲线后，会使用实测曲线中的电流插值覆盖拟合电流。

同一动力组合在同一悬停推力下得到不同电流，最终续航自然不同。

### 2.2 橙色悬停点没有落在 `mg` 交点

首页整机曲线按以下系数将单桨推力换算为整机有效推力：

```text
F_total = F_single * N_motor * truCoef * eta_coaxial
```

其中：

- `F_single`：单电机、单桨原始推力；
- `N_motor`：电机数量；
- `truCoef`：数据库动力组合的推力修正系数；
- `eta_coaxial`：共轴效率，普通构型为 `1.0`，共轴构型为 `0.8`。

旧版悬停计算只除以电机数量和共轴效率，遗漏了 `truCoef`：

```text
F_hover_single_old = W / N_motor / eta_coaxial
```

但绘图时又乘回了 `truCoef`。当 `truCoef = 0.96`、整机重量为 `1.2 kg` 时，橙点对应的曲线推力约为：

```text
1.2 * 0.96 = 1.152 kg
```

这与修复前约 `0.048 kg` 的交点误差一致。

## 3. 统一计算口径

修复后，正向和逆向都按整机有效推力反算单桨原始推力：

```text
F_hover_single = W / N_motor / truCoef / eta_coaxial
```

电流曲线仍以单桨原始推力为输入；整机推力、推重比和曲线显示继续使用修正后的有效推力。两类量不再混用。

## 4. 逆向 Selection V2 修复

涉及文件：`php/selection_v2_engine.php`

### 4.1 实测电流批量预取

新增并使用以下逻辑：

- 根据品牌、电机型号、螺旋桨和串数生成曲线主键；
- 从 `uavprop_curve_lookup` 和 `uavprop_curve_point` 批量读取候选实测曲线；
- 每批最多处理 100 个主键；
- 在候选悬停推力处对实测电流插值；
- 找不到实测电流时回退到数据库电流拟合多项式。

核心入口为：

```text
selection_v2_prime_curve_current_cache()
selection_v2_curve_current_at_thrust()
```

候选进入精算前统一预取，避免在候选循环中逐条查询数据库，不会产生 N+1 查询。

### 4.2 `truCoef` 修正

固定整机重量模式下，候选悬停推力和所需最大推力均除以当前记录的 `truCoef`：

```text
candidate_hover_thrust = required_hover_thrust / truCoef
candidate_required_max_thrust = required_max_thrust / truCoef
```

### 4.3 SQL 粗筛和最终精算保持一致

SQL 粗筛、推力排序、完整匹配和约束罚分统一比较有效推力：

```text
effective_max_thrust = coarse_max_thrust * truCoef
```

悬停效率使用实际整机重量作为有效输出，而不是未修正的单桨推力之和：

```text
hover_efficiency = actual_total_weight * 1000 / electrical_power
```

这样不会出现 SQL 粗排认为可行、PHP 精算又按另一套系数判定的情况。

## 5. 正向评估修复

涉及文件：`php/EnduranceEval.php`

### 5.1 悬停与限重计算

新增 `ee_thrust_coefficient()`，对 `truCoef` 进行统一读取和正数保护。以下计算均使用修正后的单桨悬停推力：

- 悬停电流与悬停续航；
- 悬停油门；
- 最大推荐重量的电流限制；
- 最大推荐重量的 80% 油门限制；
- 前飞状态下的单电机推力与电流；
- 悬停力效。

### 5.2 曲线与悬停点

曲线和悬停计算统一使用电池 profile 的 `calc_cell_v`，不再出现曲线按满电电压、续航按计算电压的横轴差异。

悬停油门通过 `ee_hover_throttle_from_curve()` 从页面实际使用的推力函数反解，绘图关系为：

```text
curve_y = curve_single_thrust(throttle) * N_motor * truCoef * eta_coaxial
curve_y_hover = W
```

因此橙色点会同时落在当前推力曲线和 `mg` 水平线上。

### 5.3 XML 动力学模型

悬停转速对应的是单桨原始推力，CopterSim XML 中的 `Ct` 必须对应整机有效推力。修复后先应用 `truCoef` 和共轴效率，再计算 `Ct`：

```text
F_hover_effective_single = F_hover_single * truCoef * eta_coaxial
Ct = F_hover_effective_single * g / omega_hover^2
```

这可以避免曲线修复后导出的 XML 在悬停点产生额外推力偏差。

## 6. 数据库与部署要求

本次修复不新增数据库表，也不修改现有表结构或曲线数据。

为了让实测组合在正向和逆向都使用同一实测电流，服务器应已有并已导入数据的曲线表：

```text
uavprop_curve_lookup
uavprop_curve_point
```

最低部署文件：

```text
php/selection_v2_engine.php
php/EnduranceEval.php
```

如果同一发布批次修改了 `index.html` 中的 JS 缓存版本，也应一并上传 `index.html`，避免浏览器继续使用旧静态资源。

本地 WAMP 同步路径：

```text
C:\wamp\www\rflysim.com\php\selection_v2_engine.php
C:\wamp\www\rflysim.com\php\EnduranceEval.php
```

## 7. 验收结果

测试输入：

```text
四旋翼
整机重量：1.2 kg
目标悬停续航：17 min
海拔：50 m
电池：LiPo
数据库：全部数据库
气动外形：一般，2.4
```

### 7.1 正逆向续航

对逆向返回的前 8 个候选逐个调用首页计算接口：

| 指标 | 修复后结果 |
| --- | ---: |
| 候选数量 | 8 |
| 逆向与首页最大续航误差 | `0.05 min` |
| SunnySky V4004 KV300 | `17.2 -> 17.16 min` |
| T-MOTOR MN3508 KV380 | `17.0 -> 16.99 min` |

`0.05 min` 以内的剩余差异来自逆向结果显示一位小数、首页显示两位小数以及容量档位取整。

### 7.2 曲线交点

对同一批 8 个候选，根据首页返回的悬停油门，在 `thrust_curve` 的 5% 采样点之间进行线性插值：

| 指标 | 修复后结果 |
| --- | ---: |
| 目标 `mg` | `1.2 kg` |
| 最大橙点误差 | `0.0028 kg` |
| T-MOTOR MN3508 KV380 橙点 | `1.2009 kg` |

剩余误差来自曲线推力保留三位小数、悬停油门保留一位小数以及前端 5% 采样插值。

### 7.3 XML 悬停推力

使用 T-MOTOR MN3508 KV380 验证 `Ct`、悬停转速和四电机数量反算整机悬停推力：

```text
目标重量：1.2000 kg
模型反算：1.1996 kg
```

### 7.4 回归测试

- PHP 5.5 语法检查通过；
- `git diff --check` 通过；
- LiPo、LiHV、Li-ion、LFP 均返回 8 条有效推荐；
- 续航优先和用途驱动最大速度测试通过；
- 10 组优化搜索与全量穷举对照通过；
- 优化搜索平均约 `789 ms`，全量穷举平均约 `4375 ms`，约 `5.54x` 加速。

## 8. 后续维护检查表

当动力数据库、电流拟合或实测曲线更新后，至少执行以下检查：

1. 用逆向设计生成 8 条推荐，并记录结果续航和电池容量。
2. 逐条双击进入首页，确认电池类型、串数、容量、整机重量和轴距正确传递。
3. 比较逆向续航与首页 `hover_perf.time_min`，误差应主要来自显示和容量取整。
4. 检查 `thrust_curve.source`；有实测数据时应为 `uavprop_db`。
5. 检查橙色悬停点是否同时落在主推力曲线与 `mg` 水平线上。
6. 对 `truCoef != 1` 的组合重点复测，不能只测试 `truCoef = 1` 的数据。
7. 运行四种电池、用途优先级和搜索性能 QA。

## 9. 结论

两个问题本质上不是独立的前端显示问题，而是正向和逆向在“实测电流数据源”及“原始单桨推力与整机有效推力”之间使用了不同口径。

修复后，逆向推荐、首页续航、悬停油门、整机曲线、前飞电流和 XML `Ct` 均沿用同一推力关系；实测电流通过批量预取进入逆向精算，保持一致性的同时没有恢复逐候选数据库查询。
