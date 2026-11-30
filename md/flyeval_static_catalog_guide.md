# FlyEval 静态下拉目录生成与使用指南

## 1. 用途

`tools/build_endurance_catalog.py` 用于生成 FlyEval 性能评估页的静态下拉目录：

```text
data/endurance-catalog.js
```

该目录包含以下级联关系：

```text
电机品牌 -> 电机型号 -> 螺旋桨 -> 电池串数 -> 推荐电调 + 50%油门单套拉力
```

生成后，评估页可以直接在浏览器中完成下拉联动，并显示型号、螺旋桨和电池串数的 50% 油门单套拉力悬浮提示，不再为每一级选项请求 PHP 和 MySQL。重量范围、拉力曲线和最终性能计算仍由服务器端接口完成。

## 2. 相关文件

| 文件 | 作用 |
| --- | --- |
| `tools/build_endurance_catalog.py` | 静态目录生成脚本 |
| `data/endurance-catalog.js` | 生成后的前端目录 |
| `js/endurance-eval.js` | 优先读取静态目录，缺失时回退 PHP API |
| `php/config/shice_combo_whitelist.json` | 实测品牌、型号和螺旋桨组合白名单 |
| `index.html` | 新版性能评估页面入口 |
| `eval_classic.html` | 经典界面入口 |

## 3. 环境要求

- Python 3.10 或更高版本
- 在仓库根目录执行命令
- 默认数据源文件已存在

检查 Python：

```powershell
python --version
```

## 4. 默认生成方式

在仓库根目录执行：

```powershell
python tools/build_endurance_catalog.py
```

脚本默认读取以下数据源：

1. `数据库文件/备份/FlyEval_Final_Database_20260706/sql/remodel_uavprop10k_test.sql`
2. `数据库文件/导入/kaiyue_remodel.sql`
3. `数据库文件/导入/tmotor_hobby_remodel.sql`（将 7 个 Hobby 型号从 `T-MOTOR` 精确拆分为 `T-MOTOR HOBBY`）
4. `数据库文件/导入/tmotor_store_new_remodel.sql`
5. `php/config/shice_combo_whitelist.json`

后三份增量 SQL 会按数据库导入顺序合并到基础快照。生成结果写入：

```text
data/endurance-catalog.js
```

当前数据生成结果应包含约：

```text
sourceRows: 2277
brands: 11
combinations: 1804
voltageVariants: 2277
thrust50Values: 2277
measuredBrands: 6
measuredCombinations: 757
```

这些数量会随数据库内容更新而变化。

## 5. 自定义参数

查看参数说明：

```powershell
python tools/build_endurance_catalog.py --help
```

可指定基础 SQL、实测白名单和输出文件：

```powershell
python tools/build_endurance_catalog.py `
  --source-sql "路径/remodel_uavprop10k_test.sql" `
  --measured-json "路径/shice_combo_whitelist.json" `
  --output "data/endurance-catalog.js"
```

`--source-sql` 只替换基础数据库快照。KAIYUE、T-MOTOR HOBBY 和 T-MOTOR 专业线的三份增量 SQL 路径目前固定在生成脚本中。构建器会删除基础快照中旧 `T-MOTOR` 品牌下的 7 个 Hobby 型号，避免同一型号同时出现在新旧品牌中。

## 6. 数据更新流程

数据库或实测曲线数据更新后，按以下顺序处理：

1. 更新基础 SQL 或对应的增量 SQL。
2. 重新生成 `shice_combo_whitelist.json`，保证实测组合口径同步。
3. 执行 `python tools/build_endurance_catalog.py`。
4. 检查脚本输出的品牌数、组合数和实测组合数。
5. 检查 `data/endurance-catalog.js` 的 Git 差异。
6. 修改 `index.html` 和 `eval_classic.html` 中目录脚本的 `?v=` 缓存版本。
7. 部署后使用 `Ctrl+F5` 验证品牌、型号、桨、串数和电调联动。

生成过程是确定性的：输入文件不变时，多次生成的文件内容和 SHA-256 应保持一致。

## 7. 建议检查命令

```powershell
python -m py_compile tools/build_endurance_catalog.py
python tools/build_endurance_catalog.py
git diff --check
git diff -- data/endurance-catalog.js
```

## 8. 前端运行规则

页面加载顺序必须是：

```html
<script src="data/endurance-catalog.js"></script>
<script src="js/endurance-eval.js"></script>
```

运行行为如下：

- 静态目录存在且 `schemaVersion` 受支持：所有下拉关系从本地目录读取。
- 每个电压条目的第三列是由构建脚本按 PHP 同口径预计算的 50% 油门单套拉力，用于汇总下拉悬浮提示。
- 电机型号选项的显示文字会追加 50% 油门范围，例如 `MN1130 KV45 (12.65kg~13.56kg)`；选项 `value` 仍是原始型号，不参与显示文字拼接。
- 静态目录缺失或格式不受支持：自动回退到 `EnduranceEval.php` 查询。
- 默认评估入口使用实测组合白名单。
- 从设计页以“全部数据库”模式跳转时，目录会开放所有组合。
- 最终计算仍由 PHP/MySQL 校验选择组合，不能只信任前端目录。

## 9. 直接打开 HTML 的行为

通过以下方式直接打开页面：

```text
file:///G:/rflysim.com/index.html
```

静态目录可以让品牌、型号、螺旋桨、电池串数和推荐电调正常联动，但浏览器不会执行 PHP：

- 下拉菜单可以使用。
- 重量范围和拉力曲线无法从后端刷新。
- 点击“计算”无法完成服务器端性能计算。

完整功能仍需通过 Apache/PHP/MySQL 环境访问。

## 10. 常见问题

### 下拉菜单仍为空

检查：

1. `data/endurance-catalog.js` 是否存在。
2. HTML 是否在 `endurance-eval.js` 之前加载目录文件。
3. 浏览器开发者工具中目录文件是否出现 404 或语法错误。
4. 控制台中的 `window.FLYEVAL_CATALOG` 是否有值。
5. 是否需要通过 `Ctrl+F5` 清除旧缓存。

### 新增组合没有出现在实测库

确认品牌、型号和螺旋桨名称同时存在于：

- 基础或增量 SQL
- `php/config/shice_combo_whitelist.json`

名称匹配区分实际字符串，空格、大小写或型号后缀不一致都可能导致组合被过滤。

### 是否应该把完整曲线数据也放进目录

不建议。当前目录只负责选择关系，体积约 124 KB。完整曲线数据和计算逻辑继续保留在服务端，可以避免目录膨胀，并维持统一的计算与安全校验口径。
