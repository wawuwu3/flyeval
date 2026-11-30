# FlyEval 服务器部署文件清单（master 2026-07-22）

## 1. 分析基准

- Git 分支：`master`
- 分析提交：`ffaa13ea17ce7b688de6acd11605cebba70bc13f`
- 当前正式入口：服务器 Web 根目录下的 `index.html`、`recalc.html`、`contact.html`
- 部署方式：手工复制/FTP 覆盖服务器现有站点文件
- 数据库：远程 MySQL 表 `remodel_uavprop10k_test`

本清单按当前根目录正式站生成。`flyeval_new/` 是兼容副本，不应在正式站已经使用根目录入口时整目录重复上传。

## 2. 结论

`data/UAVProp-10K.imputed_backup_clean.csv` **必须上传到服务器**，目标路径必须是：

```text
<网站根目录>/data/UAVProp-10K.imputed_backup_clean.csv
```

原因：`php/EnduranceEval.php` 使用以下相对路径读取它：

```text
php/../data/UAVProp-10K.imputed_backup_clean.csv
```

远程 MySQL 只保存电机、螺旋桨、电压、电调和最大性能等组合汇总数据；CSV 保存完整油门扫描测试点。缺少 CSV 时页面通常仍能计算，但会退回解析公式：

- 油门-拉力曲线不再使用 UAVProp-10K 实测点；
- 曲线来源显示“估算数据/解析模型”；
- 悬停油门、转速、扭矩和控制模型参数精度下降；
- 新品牌的实测筛选可能不准确。

CSV 当前大小约 `2.45 MB`。不需要把它导入 MySQL，PHP 直接读取服务器文件系统中的 CSV。

## 3. 推荐完整更新包

如果服务器不确定停留在哪个历史版本，建议按以下清单覆盖。复制时必须保持相对目录不变。

### 3.1 页面入口

```text
index.html
eval_classic.html
eval_legacy.html
recalc.html
design_classic.html
contact.html
download.html
```

作用：

- `index.html`：新版正向性能评估首页；
- `recalc.html`：新版逆向设计页；
- `eval_classic.html`、`design_classic.html`：经典界面兼容入口；
- `eval_legacy.html`：旧版算法入口；
- `contact.html`：联系页和资讯列表新排版；
- `download.html`：新版导航与下载页样式。

### 3.2 前端脚本与样式

```text
js/endurance-eval.js
js/ajaxReCalc.js
js/langData.js
js/langs.js
js/uav-assistant-widget.js
css/uav-assistant-widget.css
```

作用：

- 静态级联下拉、型号拉力范围和悬浮提示；
- 实测曲线、全油门拟合曲线和配置推荐确认；
- 逆向结果双击跳转时传递实际整机重量与轴距；
- 中英文页面文案与联系页资讯段落修复；
- 逆向设计 AI 助手及反馈交互。

### 3.3 数据文件

```text
data/endurance-catalog.js
data/UAVProp-10K.imputed_backup_clean.csv
```

两者用途不同，不能互相替代：

| 文件 | 用途 | 缺失后果 |
| --- | --- | --- |
| `endurance-catalog.js` | 浏览器端品牌、型号、桨、电压、电调及 50% 油门拉力静态目录 | 下拉回退为频繁请求 PHP；型号拉力范围/提示可能缺失 |
| `UAVProp-10K.imputed_backup_clean.csv` | PHP 端完整油门扫描与实测曲线 | 曲线和部分控制参数回退为解析估算 |

不要上传 `data/` 以外的历史 CSV 备份、爬虫原始数据或生成日志。

### 3.4 PHP 后端

```text
php/EnduranceEval.php
php/ReCalcReq_uavprop10k_test.php
php/ReCalcReq_v2.php
php/selection_v2_engine.php
php/selection_v2_preferences.php
php/shice_filter.php
php/SelectionV2AiParse.php
php/SelectionV2Feedback.php
```

### 3.5 PHP 配置数据

```text
php/config/selection_profiles.json
php/config/selection_v2_defaults.json
php/config/shice_combo_whitelist.json
php/config/shice_whitelist.json
```

其中 `shice_combo_whitelist.json` 决定“品牌 + 型号 + 螺旋桨”的实测组合口径，必须和 CSV、数据库保持同一版本。

## 4. 最近功能的最小增量包

如果服务器已经部署过 2026-07-21 的新版根目录站点，只需要补齐 2026-07-22 这轮功能，可优先复制：

```text
index.html
eval_classic.html
recalc.html
design_classic.html
contact.html

js/endurance-eval.js
js/ajaxReCalc.js
js/langData.js

data/endurance-catalog.js
data/UAVProp-10K.imputed_backup_clean.csv

php/EnduranceEval.php
php/config/shice_combo_whitelist.json
php/config/shice_whitelist.json
```

说明：CSV 的最后一次关键修复提交在 2026-07-21，但当前 PHP 曲线逻辑依赖该版本，所以仍应放进部署包，不能只上传 HTML 和 JS。

## 5. 数据库操作

本轮品牌拆分涉及远程表：

```text
remodel_uavprop10k_test
```

如果远程数据库中以下 7 个型号已经显示为 `T-MOTOR HOBBY`，则不需要再次执行 SQL：

```text
F1204 KV6500
F100 1100KV
F2004 KV1700
F50 2150KV
F30 3S
F30 4S
F30 6S
```

尚未迁移时，在 Navicat 中执行：

```text
数据库文件/导入/tmotor_hobby_brand_migration.sql
```

该 SQL 是数据库管理脚本，不需要上传到 Web 公共目录。

## 6. 不要直接覆盖的文件

### 6.1 数据库连接配置

```text
php/mysql.class.php
```

服务器上的该文件包含生产数据库地址和账号配置。部署时保留服务器现有版本，不要用本地文件直接覆盖。若必须更新，只手工修改连接参数并立即测试。

### 6.2 AI 密钥

```text
.env
```

`.env` 不在 Git 中，也不应从本地随部署包公开上传。AI 助手需要服务器端单独配置 API Key；缺失时会回退本地规则解析。

### 6.3 不属于运行时的内容

以下内容无需上传到生产 Web 目录：

```text
.git/
.data/
docs/
tools/
prototypes/
flyeval-demo.html
nav-preview.html
setup_flyeval_local.*
toggle_lan_access.*
flyeval_new/data/*.backup_*
```

## 7. `flyeval_new/` 是否需要同步

当前正式站已经提升到根目录，正常情况下只部署第 3 节的根目录文件。

只有线上仍公开使用 `/flyeval_new/eval.html` 或 `/flyeval_new/design.html` 时，才额外同步对应兼容副本：

```text
flyeval_new/eval.html
flyeval_new/eval_classic.html
flyeval_new/design.html
flyeval_new/design_classic.html
flyeval_new/js/endurance-eval.js
flyeval_new/js/ajaxReCalc.js
flyeval_new/php/EnduranceEval.php
flyeval_new/data/UAVProp-10K.imputed_backup_clean.csv
```

不要直接上传整个 `flyeval_new/data/`，其中包含大量部署不需要的原始数据、SQL 和备份文件。

## 8. 推荐上传顺序

1. 备份服务器现有同名文件和数据库表。
2. 上传 `data/` 中的静态目录与 CSV。
3. 上传 `php/config/` 白名单和 PHP 后端文件。
4. 上传 JS、CSS。
5. 最后上传 HTML 页面，使新的缓存版本引用在依赖文件就绪后生效。
6. 保留服务器原有 `php/mysql.class.php` 和 `.env`。
7. 确认 PHP 进程对 CSV 有读取权限。
8. 若启用反馈记录，确认站点或其上级目录的 `logreport/` 可写。

## 9. 上线后验证

### 9.1 文件与接口

- 打开 `index.html`，电机品牌下拉应立即有内容；
- 浏览器网络面板中 `data/endurance-catalog.js` 返回 `200`；
- 访问 `php/EnduranceEval.php?action=meta&db=9`，应返回 `success: true`；
- 选择有实测数据的组合后，曲线来源应显示“实测数据”，不能显示“估算数据”。

### 9.2 功能回归

- `T-MOTOR` 与 `T-MOTOR HOBBY` 应显示为两个品牌；
- 电机型号选项应显示类似 `MN1130 KV45 (12.65kg~13.56kg)`；
- 逆向设计结果双击跳转首页后，整机重量和轴距应等于结果行数据；
- `SunnySky V2806 KV650 + EOLO CN12X5 + 4S + 600mAh + 0.5kg` 测试时，曲线 `mg` 应为 `0.5kg`，不能沿用旧的 `2.1kg`；
- 联系页资讯条目之间不应再出现额外空白行；
- 中英文切换后，资讯列表都应保持 5 条且排版一致。

## 10. 最小部署结论

不能只上传 HTML 和 JS。当前版本至少还必须同步：

```text
data/endurance-catalog.js
data/UAVProp-10K.imputed_backup_clean.csv
php/EnduranceEval.php
php/config/shice_combo_whitelist.json
php/config/shice_whitelist.json
```

否则页面可能能打开，但会出现下拉提示缺失、实测曲线退化、品牌筛选与数据库不一致等问题。
