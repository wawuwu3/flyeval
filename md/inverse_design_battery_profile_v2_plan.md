# 逆向设计多电池类型与 V2 核心参数化方案

## 文档状态

- 状态：仓库与本地 WAMP 已实施，待浏览器可视化验收和服务器发布。
- 整理日期：2026-07-24。
- 适用范围：FlyEval 逆向设计页、Selection V2 求解引擎、正向评估电池模型和 AI 选型助手。
- 目标方案：共享电池模型 + Selection V2 核心参数化。

### 实施结果

- 已新增根目录与 `flyeval_new` 各自独立部署的 `battery_profiles.php`。
- 正向评估和 Selection V2 已读取同一份本地 profile，四种计算电压为 `3.60 / 3.80 / 3.60 / 3.20 V/芯`。
- 逆向页面、结果定位包、双击跳转和 AI 选型助手已完整传递电池类型。
- master 根目录设计页在“电池类型”旁提供中英文对比提示，说明四类电池的典型差异及其对推荐计算的影响。
- 已新增 `tools/qa_selection_v2_batteries.py`，仓库与 WAMP 的两套入口均通过四电池接口测试，每种返回 8 条配置。
- master 根目录的实际设计入口 `recalc.html` 已完成改造并同步到本地 WAMP；HTTP 检查返回 `200`，四个电池选项与 `20260724_battery_v2` 缓存版本均已生效。
- 当前会话没有可用浏览器实例，桌面/窄屏可视化点击验收仍需在浏览器中完成。
- 本次不涉及数据库表结构或 SQL 数据迁移。

## 1. 背景与结论

当前逆向设计页面只提供 LiPo，虽然前端请求已经把电池类型放在第 7 个参数中，但 Selection V2 仅解析了该参数，实际计算仍固定使用 LiPo 口径：

- 电池能量密度固定为 `140 Wh/kg`。
- 数据库及实际动力计算都固定按 `4.0 V/芯`。
- 推荐电池固定显示 `LiPo` 和 `3.7 V/芯`。
- 双击推荐配置跳转正向页面时固定传递 `battype=lipo`。
- AI 选型助手没有读取、展示或填写电池类型。

因此，仅在 HTML 中增加 LiHV、三元锂和 LFP 选项只能改变界面，不能改变计算结果。要与正向评估保持同一口径，需要参数化 Selection V2 的电压、能量密度、电池质量和结果传递逻辑。

本次改造不需要重写电机、螺旋桨候选筛选和动态权重评分框架，也不需要修改 `remodel_uavprop10k_test`。

## 2. 改造目标

### 2.1 必须实现

1. 逆向设计支持普通 LiPo、LiHV、Li-ion（三元锂）和 LFP。
2. 正向评估和逆向求解从同一个本地 PHP 电池 profile 读取参数。
3. 所选电池类型参与最大推力、悬停电流、容量、电池重量和效率计算。
4. 推荐结果显示正确的电池类型、标称电压、倍率和容量。
5. 双击逆向结果进入正向页面后保留相同电池类型。
6. AI 选型助手能够读取、显示和填写电池类型。
7. 旧请求中的 `battery_type=0` 继续表示 LiPo。
8. 根目录与 `flyeval_new` 两套运行文件保持功能一致。

### 2.2 本期不做

1. 不修改动力数据库表结构和现有动力实测数据。
2. 不重写 Selection V2 的动态权重、候选多样性和 Top 8 选择逻辑。
3. 不在每个候选上执行多轮电压、内阻、转速和推力迭代。
4. 不扩展已经停止作为默认入口的旧 `ReCalcReq.php` 和 `ReCalcReq_uavprop10k_test.php` 算法。
5. 不将电池 profile 存入数据库；首版继续使用版本控制下的 PHP 配置。

## 3. 当前调用链

当前新版和经典逆向页面都设置了：

```javascript
window.forceSelectionV2Mode = true;
```

实际调用链为：

```text
recalc.html / design_classic.html
    -> js/ajaxReCalc.js::ReCalc()
    -> php/ReCalcReq_v2.php
    -> php/selection_v2_engine.php::selection_v2_run()
    -> remodel_uavprop10k_test
```

请求 `key` 当前格式为：

```text
旋翼结构,重量类型,重量,悬停时间,海拔,设计用途,电池类型,数据库范围,飞行速度
```

电池类型继续使用数字 ID，避免改变日志数据库字段和旧请求格式：

```text
0 = lipo
1 = lihv
2 = liion
3 = lfp
```

服务端统一将数字 ID 映射为字符串 key。`liion` 仅为接口和代码中的内部键，页面及结果统一显示标准名称 `Li-ion`（中文可补充“三元锂”）。未知值、空值和越界值回退为 `lipo`。

## 4. 共享电池模型

### 4.1 文件布局

新增：

```text
php/battery_profiles.php
flyeval_new/php/battery_profiles.php
```

每个部署目录中的正向和逆向 PHP 都引用本目录下的共享文件。两套文件内容保持一致，但不跨目录 `require`，保证根站点和 `flyeval_new` 可以独立部署。

共享模块建议提供以下函数：

```text
flyeval_battery_profiles()
flyeval_normalize_battery_type($value)
flyeval_battery_profile($value)
flyeval_battery_type_id($key)
flyeval_battery_pack_resistance($profile, $capacity_mah, $series_cells)
flyeval_voltage_under_load($base_voltage, $cutoff_voltage, $current, $resistance)
```

实现必须兼容远程旧 PHP，避免短数组、标量类型声明、返回类型声明和其他高版本语法。

### 4.2 初始 profile

计算电压采用截图确认的电芯平台电压；标称、满电、截止电压、能量密度、连续倍率和内阻暂沿用当前正向评估参数，先实现正反向口径统一：

| ID | key | 显示名称 | 计算电压/芯 | 标称电压/芯 | 满电电压/芯 | 截止电压/芯 | 能量密度 | 连续倍率 | 参考容量 | 单芯内阻 |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | `lipo` | 普通 LiPo | 3.60 V | 3.70 V | 4.20 V | 3.50 V | 182.1 Wh/kg | 25.0 C | 28.0 Ah | 0.0 mΩ |
| 1 | `lihv` | LiHV | 3.80 V | 3.95 V | 4.45 V | 3.00 V | 280.0 Wh/kg | 5.0 C | 22.0 Ah | 0.0 mΩ |
| 2 | `liion` | Li-ion（三元锂） | 3.60 V | 3.60 V | 4.20 V | 2.50 V | 230.0 Wh/kg | 10.7 C | 4.2 Ah | 16.0 mΩ |
| 3 | `lfp` | LFP | 3.20 V | 3.30 V | 3.60 V | 2.00 V | 112.9 Wh/kg | 20.0 C | 2.6 Ah | 10.0 mΩ |

这些参数代表当前系统的等效模型，不等于所有商品电池。尤其是 LiHV 的 `280 Wh/kg` 对部分高倍率产品可能偏乐观，上线后应根据真实电池样本单独校准。

## 5. 电压口径

设数据库候选组合的串数为 `S = VoltageV`：

```text
数据库参考电压 Vdb      = S * 4.0
动力计算电压 Vcalc      = S * profile.calc_cell_v
电池标称电压 Vnom       = S * profile.nominal_cell_v
电池满电电压 Vfull      = S * profile.full_cell_v
电池截止电压 Vcutoff    = S * profile.cutoff_cell_v
```

`Vdb` 必须继续使用 `4.0 V/芯`。现有 `MaxSpeed`、`MaxThrustKg`、电流拟合系数和动力曲线均以数据库参考工况为基础，直接把数据库基准改成某种化学体系会破坏数据含义。

## 6. Selection V2 核心参数化

### 6.1 最大推力和最大转速

数据库参考工况先拟合电机/螺旋桨等效系数：

```text
Ke = 0.97 / KV
Kn = (Vdb - Ke * Ndb) / (rho0 * Ndb^2)
```

再使用所选电池的 `Vcalc` 和当前空气密度求最大转速：

```text
rho * Kn * Ncalc^2 + Ke * Ncalc - Vcalc = 0
```

最后按转速平方折算最大推力：

```text
Tmax_calc = Tmax_db * (rho / rho0) * (Ncalc / Ndb)^2
```

同串数下，LiHV 的计算电压最高，LiPo 与 Li-ion 相同，LFP 最低。候选推力、推重比和可行性会因此发生真实变化。

### 6.2 悬停电流

保留现有两条计算路径：

1. 数据库有 `tKgiAp2/tKgiAp1/tKgiAp0` 时，按悬停推力计算电流并按目标转速修正。
2. 拟合系数缺失时，按悬停推力占最大推力的比例估算电流。

函数需要显式接收 `Vdb`、`Vcalc` 和目标最大转速，避免内部继续隐式使用 `S * 4.0`。

### 6.3 容量和电池质量

继续使用当前逆向算法的可用容量比例 `usable_ratio = 0.9`：

```text
最低容量 Ah = 目标悬停时间 h * 悬停总电流 A / 0.9
电池能量 Wh = 容量 Ah * Vnom
电池重量 kg = 电池能量 Wh / energy_density_whkg
最大容量 Ah = 可用电池重量 kg * energy_density_whkg / Vnom
```

现有所有以 `S * 4.0` 计算电池重量、可用容量和剩余负载的位置，都应改成 `Vnom`。`0.9` 只表示可用容量比例，不应混入标称电压。

### 6.4 效率和压降

候选排序中的悬停力效继续沿用正向当前口径：

```text
hover_eff = 总悬停拉力 g / (悬停总电流 A * Vcalc)
```

选择推荐容量后，使用共享 profile 估算电池包内阻和负载电压：

```text
Vload = max(Vcutoff, Vcalc - I * Rpack)
```

首版不使用 `Vload` 再次迭代求推力。`Vload` 用于结果说明和安全判断，避免给每个候选加入多轮迭代后显著增加耗时或产生收敛问题。

### 6.5 放电倍率

继续保留当前推荐倍率的安全系数计算，但必须增加化学体系可行性判断：

```text
required_c = 最大总电流 A / 推荐容量 Ah
```

首版建议采用“降分 + 警告”，而不是立即硬淘汰：

- `required_c <= profile.continuous_c`：正常。
- 略微超过：降低安全分并输出倍率不足提示。
- 严重超过：候选进入部分匹配，不应作为完全匹配结果。

这样可以避免生成“三元锂 30C”之类难以落地的推荐，又不会因为 profile 参数尚未充分校准而一次性淘汰大量候选。

## 7. 推荐结果和页面跳转

推荐电池显示格式：

```text
LiHV 6S-23.7V-15C-10000mAh
Li-ion 6S-21.6V-20C-12000mAh
LFP 6S-19.8V-25C-8000mAh
```

其中显示电压使用 `Vnom`，不是 `Vcalc` 或 `Vfull`。

当前定位包格式：

```text
brand|model|voltage|prop|capacity
```

建议扩展为：

```text
brand|model|voltage|prop|capacity|battery_type_key
```

`ajaxReCalc.js` 同时兼容五段和六段格式。新格式双击跳转时将第六段写入正向页面的 `battype`；旧格式继续回退为当前下拉值或 `lipo`。

这样即使用户在计算后改动下拉框但没有重新计算，结果行仍携带计算当时的电池类型，不会发生逆向按 LFP 计算、正向却按 LiPo 打开的情况。

## 8. 页面和 AI 助手

### 8.1 页面选项

逆向页面增加：

```html
<option value="0">普通 LiPo</option>
<option value="1">LiHV</option>
<option value="2">Li-ion（三元锂）</option>
<option value="3">LFP</option>
```

英文页面显示 `Standard LiPo`、`LiHV`、`Li-ion NMC` 和 `LFP`；中文页面显示 `普通 LiPo`、`LiHV`、`Li-ion（三元锂）` 和 `LFP`。选项文本应走现有语言字典，不在页面脚本中重复维护。

### 8.2 AI 选型助手

AI 助手参数模型增加可选字段：

```text
battery_type: lipo | lihv | liion | lfp
```

需要同步处理：

1. `getPageParams()` 读取 `#reBatType`。
2. 任务理解卡显示电池类型。
3. `fillPage()` 将 AI 返回值映射成数字 ID 并写入下拉框。
4. AI 未返回电池类型时保留用户当前选择，不强制重置为 LiPo。
5. AI 请求和反馈日志只记录规范化 key，不记录自由文本。

## 9. 文件范围

### 9.1 新增文件

```text
php/battery_profiles.php
flyeval_new/php/battery_profiles.php
```

### 9.2 核心 PHP

```text
php/EnduranceEval.php
flyeval_new/php/EnduranceEval.php
php/selection_v2_engine.php
flyeval_new/php/selection_v2_engine.php
```

正向评估保留现有 `ee_battery_profile()` 调用接口时，可以让它变成共享模块的薄包装，减少正向代码改动范围。

### 9.3 页面和 JavaScript

```text
recalc.html
flyeval_new/design.html
design_classic.html
flyeval_new/design_classic.html
js/ajaxReCalc.js
flyeval_new/js/ajaxReCalc.js
js/uav-assistant-widget.js
flyeval_new/js/uav-assistant-widget.js
js/langData.js
flyeval_new/js/langData.js
```

页面引用的 `ajaxReCalc.js`、AI 助手和语言脚本都应更新缓存版本。

### 9.4 测试工具

```text
tools/qa_selection_v2.py
tools/compare_selection_algorithms.py
docs/selection_eval_cases.csv（仅在需要新增固定用例时）
```

## 10. 数据库和日志兼容

本方案不修改：

```text
remodel_uavprop10k_test
selection_v2_run_log
selection_v2_daily_stats
```

原因：

- 动力数据库继续保存数据库参考串数和动力参数。
- 请求中的 `battery_type` 继续为 `0/1/2/3`，现有日志数字字段可继续使用。
- 电池 profile 是算法配置，不需要写入每条动力数据。

日志和报告工具需要增加 ID 到名称的显示映射，但不需要执行 SQL 迁移。

## 11. 服务端隐藏风险

| 风险 | 级别 | 处理方式 |
|---|---|---|
| 前端先上线、后端仍为旧算法 | 高 | 先部署共享 PHP 和核心引擎，最后部署 HTML。 |
| 共享文件漏传导致 PHP 500 | 高 | 部署清单必须包含两份 `battery_profiles.php`，上传后执行接口冒烟测试。 |
| 根目录和 `flyeval_new` 被整文件互相覆盖 | 高 | 两套现有 PHP 哈希不同，应分别打补丁，不能简单复制覆盖。 |
| LiPo 容量和 Top 8 排序变化 | 高 | 保存旧基线，按“统一正向口径”验收，不要求与旧逆向完全相同。 |
| LiHV 能量密度偏乐观 | 高 | 首版复用正向值，结果标记为等效估算，后续按实物数据校准。 |
| 推荐倍率不符合实际产品 | 高 | 增加连续倍率降分和警告，严重超限进入部分匹配。 |
| LiHV 满电电压超过电调能力 | 高 | 使用 `Vfull` 提示风险；缺少电调上限数据时不得声称严格兼容。 |
| 远程 PHP 版本过旧 | 中 | 上线前查询 `PHP_VERSION`；共享模块使用 PHP 5.3/5.5 兼容语法。 |
| 浏览器缓存旧 JS | 中 | 更新查询版本并用开发者工具确认实际加载文件。 |
| APC/OPcache 保留旧 PHP | 中 | 上传后检查服务器缓存配置，必要时重启 PHP/Apache。 |
| AI 或双击跳转丢失电池类型 | 中 | 对四种电池分别执行 AI 填表和双击跳转验收。 |
| 候选计算耗时增加 | 低 | profile 在候选循环外解析；首版不做多轮电压迭代。 |

## 12. 实施步骤

### 阶段 1：建立基线

1. 使用当前 LiPo 算法保存典型任务的原始响应和 Top 8。
2. 覆盖轻型、重载、长续航、高速、高海拔和共轴任务。
3. 记录响应时间、候选数量、第一名配置和警告码。

### 阶段 2：共享正向 profile

1. 新建共享电池模块。
2. 将正向 profile 迁入共享模块，并按截图修正四种计算电压。
3. 保留正向调用接口并执行四种电池回归。
4. 确认正向结果没有因重构产生额外变化。

### 阶段 3：参数化 Selection V2

1. 从 `mission.battery_type` 获取 profile。
2. 在候选循环外计算 profile 常量。
3. 将 `Vdb`、`Vcalc`、`Vnom` 和 profile 传入候选计算。
4. 替换容量、质量、效率和推荐字符串中的硬编码。
5. 增加倍率风险和满电电压风险信息。

### 阶段 4：页面、跳转和 AI

1. 增加四种电池选项和语言文本。
2. 扩展结果定位包并兼容旧格式。
3. 双击跳转传递实际 `battype`。
4. AI 助手读取、显示并填写电池类型。
5. 更新脚本缓存版本。

### 阶段 5：本地验收

1. 同步到 WAMP。
2. 执行 PHP 语法检查和 Selection V2 CLI QA。
3. 在浏览器验证桌面和窄屏页面。
4. 检查四种电池的正向、逆向和跳转一致性。
5. 对比改造前后的 LiPo 排序变化并形成记录。

### 阶段 6：服务器发布

1. 备份将要替换的 PHP、JS 和 HTML。
2. 上传两份共享电池模块。
3. 上传正向和逆向 PHP。
4. 使用旧 `battery_type=0` 请求验证 LiPo 接口。
5. 上传 JS、语言文件和 AI 助手。
6. 最后上传 HTML。
7. 清理服务器 PHP 缓存并强制刷新浏览器缓存。
8. 执行四种电池的冒烟测试并检查 Selection V2 日志。

## 13. 测试矩阵

至少覆盖以下组合：

| 维度 | 用例 |
|---|---|
| 电池类型 | LiPo、LiHV、Li-ion（三元锂）、LFP |
| 重量口径 | 整机重量、负载重量、机架+负载重量 |
| 结构 | 四旋翼、六旋翼、Y6、X8 |
| 任务 | 悬停、长续航、负载、高速、高海拔 |
| 数据范围 | 完整实测数据库、全部数据库 |
| 页面 | 新版设计页、经典设计页 |
| 联动 | 手动计算、AI 填表、双击跳转正向页面 |

每个用例检查：

1. 接口没有 PHP warning、fatal error、`NaN`、负容量和负电池重量。
2. 正常任务返回 8 个候选，或者返回可解释的部分匹配警告。
3. 推荐电池名称与所选类型一致。
4. 显示标称电压等于 `S * nominal_cell_v`。
5. 推荐容量和电池重量互相可反算。
6. 动力计算电压满足 LiHV > LiPo = Li-ion > LFP。
7. 倍率不足和满电电压风险能够被识别。
8. 双击跳转后正向页面的电池类型、串数和容量一致。
9. AI 助手不会把用户选择无故重置为 LiPo。
10. 单次 Selection V2 请求耗时没有明显超出当前阈值。

## 14. 验收标准

功能完成需要同时满足：

- 四种电池都能影响逆向计算，而非仅改变文字。
- 正向和逆向读取相同 profile 参数。
- 旧 `battery_type=0` 请求继续工作。
- 不需要数据库结构变更。
- 双击跳转和 AI 助手完整传递电池类型。
- LiPo 行为变化有基线报告和明确解释。
- 新增倍率与满电电压风险不会被静默忽略。
- 本地 WAMP 和服务器端均通过四电池冒烟测试。

## 15. 回滚方案

如上线后出现异常：

1. 先恢复旧 HTML 或暂时只保留 LiPo 选项，阻止用户选择新类型。
2. 恢复旧 `ajaxReCalc.js` 和 AI 助手，停止传递新定位字段。
3. 恢复旧 `selection_v2_engine.php` 和 `EnduranceEval.php`。
4. 共享 `battery_profiles.php` 可以保留；没有文件引用时不会产生运行影响。
5. 不需要回滚数据库，因为本方案没有数据库迁移。

回滚后使用原 LiPo 请求重新验证 Selection V2 和正向评估接口。

## 16. 实施前确认项

开始编码前应确认：

1. 接受 LiPo 从逆向旧口径统一到正向现有口径，允许推荐结果和排序变化。
2. 首版按截图修正计算电压，其余正向 profile 参数暂沿用现值，后续校准另行安排。
3. 倍率不足采用“降分 + 警告 + 严重超限进入部分匹配”。
4. 电调满电电压兼容性在缺少结构化上限数据时仅提供风险提示。
5. 旧逆向接口不扩展，只维护当前默认的 Selection V2。
