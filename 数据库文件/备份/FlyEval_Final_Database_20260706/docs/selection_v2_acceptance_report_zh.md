# Selection V2/V2.1 例程验收文档

验收日期：2026-06-12  
验收对象：FlyEval/RflySim 多旋翼动力选型网站 Selection V2 与 V2.1 新功能

## 0. 文档适用范围

本文档适用于 `rflysim.com` 完整仓库版本。当前交付逻辑是：将本地 WAMP 中已经跑通的网站版本同步到待上传的 `rflysim.com` 仓库；后续同事从 Gitea 拉取该仓库后，复制到 WAMP 的 `www` 目录，即可按本文档复现页面、数据库、AI 和算法验收。

本文档所在位置：

```text
rflysim.com/docs/selection_v2_acceptance_report_zh.md
```

配套使用文档：

```text
rflysim.com/docs/flyeval_selection_v2_user_guide_zh.md
```

配图建议统一放在：

```text
rflysim.com/docs/assets/selection_v2/
```

两个文档共用这一套图片目录即可，不需要分别建立两个 assets 目录。Markdown 中可使用类似 `assets/selection_v2/xxx.png` 的相对路径引用。

## 1. 路径和环境约定

本文后续命令默认使用以下真实路径，便于直接复制运行：

| 路径 | 含义 |
| --- | --- |
| `C:\zzy_test\rflysim.com` | 从 Gitea 拉取、准备上传的 `rflysim.com` 仓库目录示例。每个人克隆位置可以不同，如果不是这个目录，把命令里的 `$repoRoot` 改成自己的仓库目录即可。 |
| `C:\wamp` | WAMPServer 安装目录。建议安装到 C 盘根目录，避免路径过深或中文路径导致 PHP/MySQL 工具不好找。 |
| `C:\wamp\www\rflysim.com` | WAMP 实际运行的网站目录，也是浏览器访问 `http://127.0.0.1/rflysim.com` 时对应的项目目录。 |
| `http://127.0.0.1/rflysim.com` | 浏览器访问项目的基础 URL。 |
| `C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe` | WAMP 自带 MySQL 命令行客户端。 |
| `C:\wamp\bin\php\php5.5.12` | WAMP 自带 PHP 目录。 |
| `C:\wamp\bin\php\php5.5.12\php.exe` | WAMP 自带 PHP CLI。 |
| `C:\nodejs\node.exe` | Node.js 可执行文件示例，用于 JS 静态语法检查。 |

本文默认 MySQL 使用 WAMP 常见配置：

```text
user = root
password = 空
database = bdm258386620_db
```

项目主数据库连接文件 `rflysim.com/php/mysql.class.php` 已按 `root` 空密码路线配置。若某台电脑手动设置了 MySQL root 密码，应先改回空密码，或同步修改项目数据库连接配置后再验收。为减少分支，本文只保留 root 空密码路线。

Python 相关脚本要求使用 Python 3.12。文档中用 `$python = "python"` 表示命令行里能直接调用 Python 3.12；如果本机 `python` 不是 3.12，请把 `$python` 改成本机 Python 3.12 的完整路径，例如：

```powershell
$python = "C:\Users\你的用户名\AppData\Local\Programs\Python\Python312\python.exe"
```

检查 Python 版本：

```powershell
& $python --version
```

预期为 `Python 3.12.x`。

## 2. 验收目标和结论

验收目标：

1. 同事从 Gitea 拉取 `rflysim.com` 后，能复制到 WAMP 并打开 V2 页面。
2. 基础数据库和 V2 新增表能正确导入。
3. Selection V2 页面功能、AI 选型和 V2.1 反馈闭环能实际使用。
4. 算法对比脚本、QA 脚本和反馈分析脚本能用 Python 3.12 复跑。
5. 代码和文档足够支撑后续同事继续开发或二次验收。

当前验收结论：

| 项目 | 结论 | 说明 |
| --- | --- | --- |
| WAMP 页面运行 | 通过 | `http://127.0.0.1/rflysim.com/recalc.html?algo=v2` 可访问 |
| 数据库导入 | 通过 | 基础库 + 最终逆向组合表 `remodel_uavprop10k_test` 已导入 |
| V2 页面功能 | 通过 | AI 选型、填入页面、填入并计算、修改档位后重新计算均可用 |
| AI 大模型解析 | 通过 | 后端接口实测可返回 `source=deepseek` |
| V2.1 反馈闭环 | 通过 | “有用 / 不合适 + 原因”能写入 JSONL 日志 |
| 反馈分析脚本 | 通过 | Python 3.12.10 复跑通过 |
| 算法验收 | 通过 | `compare_selection_algorithms.py` 与 `qa_selection_v2.py` 复跑通过，QA 全 True |
| 源码验收 | 通过 | PHP 语法检查与 JS 静态语法检查通过 |

重要边界：

- V2 当前仍是灰度入口，不替代旧入口。
- V2.1 当前是“反馈采集 + 离线分析”，不是实时在线学习。
- `.env.example` 参考原版 `.env` 生成，仅清空 API key；真实 key 由团队内部渠道填写到本机 `.env`。

## 3. 从 Gitea 到 WAMP 页面打开

### 3.1 安装 WAMPServer

仓库内已放入 WAMPServer 2.5 安装包：

```text
C:\zzy_test\rflysim.com\数据库备份\wamp_2.5_XiaZaiBa.zip
```

压缩包内的安装程序为：

```text
wampserver2.5-Apache-2.4.9-Mysql-5.6.17-php5.5.12-32b.exe
```

安装步骤：

1. 解压 `C:\zzy_test\rflysim.com\数据库备份\wamp_2.5_XiaZaiBa.zip`；
2. 运行 `wampserver2.5-Apache-2.4.9-Mysql-5.6.17-php5.5.12-32b.exe`；
3. 安装路径建议选择 `C:\wamp`；
4. 安装完成后启动 WAMPServer；
5. 右下角 WAMP 图标应变为绿色。

如果图标不是绿色，通常是 Apache 或 MySQL 没有启动。常见原因是 80 端口被占用，可先关闭 IIS、其他 Apache/Nginx、部分代理软件或占用 80 端口的服务后重启 WAMP。

### 3.2 准备仓库目录

从 Gitea 拉取 `rflysim.com` 仓库。本文以以下仓库目录为例：

```text
C:\zzy_test\rflysim.com
```

如果同事克隆到了其他位置，把下面命令中的 `$repoRoot` 改成自己的仓库目录即可。仓库根目录下应能看到：

```text
rflysim.com/recalc.html
rflysim.com/php
rflysim.com/js
rflysim.com/css
rflysim.com/docs
rflysim.com/数据库备份
```

### 3.3 复制到 WAMP 运行目录

网站运行目录建议固定为：

```text
C:\wamp\www\rflysim.com
```

最终结构应为：

```text
C:\wamp\www\rflysim.com\recalc.html
C:\wamp\www\rflysim.com\php
C:\wamp\www\rflysim.com\js
C:\wamp\www\rflysim.com\css
```

不要放成双层目录：

```text
C:\wamp\www\rflysim.com\rflysim.com\recalc.html
```

复制命令：

```powershell
$repoRoot = "C:\zzy_test\rflysim.com"
$webRoot = "C:\wamp\www\rflysim.com"

New-Item -ItemType Directory -Force $webRoot
robocopy $repoRoot $webRoot /E /XD .git logreport /XF .env .env.backup_* *.backup_* Thumbs.db /R:1 /W:1
```

说明：

- `$repoRoot` 是从 Gitea 拉下来的仓库目录；
- `$webRoot` 是 WAMP 实际运行的网站目录；
- 复制时不复制 `.git`，避免把 WAMP 运行目录当作提交目录；
- 复制时不覆盖 `.env`，避免把本机 AI key 或代理配置误覆盖。

复制后检查：

```powershell
Test-Path "C:\wamp\www\rflysim.com\recalc.html"
Test-Path "C:\wamp\www\rflysim.com\php"
Test-Path "C:\wamp\www\rflysim.com\js"
Test-Path "C:\wamp\www\rflysim.com\css"
```

预期四行均为 `True`。

### 3.4 启动 WAMP 并打开页面

启动 WAMPServer 后，右下角图标应为绿色。先访问：

```text
http://127.0.0.1/
```

能打开 WAMP 首页后，再访问旧入口：

```text
http://127.0.0.1/rflysim.com/recalc.html
```

旧入口正常后，再访问 V2/V2.1 入口：

```text
http://127.0.0.1/rflysim.com/recalc.html?algo=v2
```

如果 Apache 使用非 80 端口，例如 8080，则 URL 改为：

```text
http://127.0.0.1:8080/rflysim.com/recalc.html?algo=v2
```

页面打开的预期：

- 页面能正常显示；
- 右下角能看到 `AI 选型`；
- 地址栏保留 `?algo=v2`；
- 旧入口和 V2 入口均能访问。

常见问题：

| 现象 | 常见原因 | 处理 |
| --- | --- | --- |
| `127.0.0.1` 打不开 | WAMP/Apache 未启动 | 启动 WAMP，确认图标为绿色 |
| WAMP 首页能打开，但项目 404 | 目录没放到 `C:\wamp\www\rflysim.com` | 检查是否多了一层目录 |
| 页面没有新功能 | 浏览器缓存旧 JS/CSS | 按 `Ctrl+F5` 强制刷新 |
| URL 需要端口 | Apache 未使用 80 端口 | 使用 `127.0.0.1:端口号` |

## 4. 数据库导入验收

### 4.1 SQL 文件位置

当前最终版数据包：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706
```

最终网站必需 SQL：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\sql\bdm258386620_db.sql
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\sql\remodel_uavprop10k_test.sql
```

### 4.2 路径检查

先设置命令变量。`$repoRoot` 是从 Gitea 拉下来的仓库目录；如果你的仓库不在 `C:\zzy_test\rflysim.com`，把这一行改成自己的实际仓库目录。

```powershell
$repoRoot = 'C:\zzy_test\rflysim.com'
$webRoot = 'C:\wamp\www\rflysim.com'
$dbPackage = Join-Path $repoRoot '数据库备份\FlyEval_Final_Database_20260706'
$mysql = 'C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe'

$baseSql = Join-Path $dbPackage 'sql\bdm258386620_db.sql'
$testSql = Join-Path $dbPackage 'sql\remodel_uavprop10k_test.sql'
$uavpropCsv = Join-Path $dbPackage 'data\UAVProp-10K.imputed_backup_clean.csv'

Test-Path $mysql
Test-Path $dbPackage
Test-Path $baseSql
Test-Path $testSql
Test-Path $uavpropCsv
```

验收预期以上各行均为 `True`。如果 `$dbPackage`、`$testSql` 或 `$uavpropCsv` 对应结果为 `False`，说明最终版数据包不完整。先重新同步仓库到 WAMP：

```powershell
robocopy $repoRoot $webRoot /E /XD .git logreport /XF .env .env.backup_* *.backup_* Thumbs.db /R:1 /W:1
```

同步后再次检查：

```powershell
Test-Path $baseSql
Test-Path $testSql
Test-Path $uavpropCsv
```

预期均为 `True` 后，再继续导入数据库。

如果 `$mysql` 对应结果为 `False`，说明本机 WAMP 的 MySQL 路径不同，用下面命令查找：

```powershell
Get-ChildItem 'C:\wamp\bin\mysql' -Recurse -Filter mysql.exe | Select-Object FullName
```

然后把 `$mysql` 改成查到的实际路径。

### 4.3 创建并导入数据库

检查 MySQL：

```powershell
& $mysql --version
& $mysql -u root -e "SELECT VERSION();"
```

创建数据库：

```powershell
& $mysql -u root -e "DROP DATABASE IF EXISTS bdm258386620_db; CREATE DATABASE bdm258386620_db DEFAULT CHARACTER SET utf8;"
```

导入基础库。该 SQL 约 631 MB，执行时长时间没有输出是正常现象：

```powershell
$importBase = '"' + $mysql + '" -u root --default-character-set=utf8 bdm258386620_db < "' + $baseSql + '"'
cmd.exe /c $importBase
```

导入最终逆向组合表：

```powershell
$importTest = '"' + $mysql + '" -u root --default-character-set=utf8 bdm258386620_db < "' + $testSql + '"'
cmd.exe /c $importTest
```

复制评估页需要直接读取的补齐厂商测试 CSV：

```powershell
$siteRoot = Join-Path $webRoot 'flyeval_new'
New-Item -ItemType Directory -Force (Join-Path $siteRoot 'data')
Copy-Item -LiteralPath $uavpropCsv -Destination (Join-Path $siteRoot 'data\UAVProp-10K.imputed_backup_clean.csv') -Force
```

正常情况下导入命令没有明显输出，回到 PowerShell 提示符表示执行完成。如果出现“系统找不到指定的路径”，优先回到 4.2 重新检查 `$mysql`、`$baseSql`、`$testSql`、`$uavpropCsv`。

### 4.4 检查导入结果

```powershell
& $mysql -u root -e "USE bdm258386620_db; SELECT COUNT(*) AS motor_rows FROM motor; SELECT COUNT(*) AS propeller_rows FROM propeller; SELECT COUNT(*) AS esc_rows FROM esc; SELECT COUNT(*) AS battery_rows FROM battery; SELECT COUNT(*) AS test_rows FROM remodel_uavprop10k_test;"
```

预期：

```text
motor / propeller / esc / battery：均大于 0
remodel_uavprop10k_test：约 2235 行
```

用途说明：

- `remodel` 是旧生产表，不应覆盖；
- `remodel_uavprop10k_test` 是当前设计页和评估页实际查询的候选表。
- `remodel_uavprop10k_stage` 是历史整理中间表，当前最终网站不直接查询。

如果页面打开但无法计算，优先检查：

- MySQL 服务是否启动；
- `bdm258386620_db` 是否存在；
- `remodel_uavprop10k_test` 是否已导入；
- `C:\wamp\www\rflysim.com` 是否是浏览器实际访问的项目目录；
- `rflysim.com/php/mysql.class.php` 是否仍为 `root` 空密码。

## 5. AI 接口配置验收

### 5.1 验收目标

AI 选型助手的完整链路是：

```text
AI 选型助手前端
  -> rflysim.com/php/SelectionV2AiParse.php
  -> 读取 C:\wamp\www\rflysim.com\.env
  -> 调用 DeepSeek chat/completions
  -> 返回 Selection V2 页面可用的参数
```

如果 DeepSeek 调用失败，后端会自动退回本地规则解析并返回 `source=local_rule`。因此页面能解析参数不等于大模型已接入；AI 接口验收必须以 `source=deepseek` 为准。

### 5.2 配置 `.env`

AI 配置文件位于网站运行根目录：

```text
C:\wamp\www\rflysim.com\.env
```

仓库中提供模板：

```text
rflysim.com/.env.example
```

复制模板：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
Copy-Item -LiteralPath (Join-Path $webRoot ".env.example") -Destination (Join-Path $webRoot ".env") -Force
```

编辑 `C:\wamp\www\rflysim.com\.env`，填入团队分发的真实 key：

```env
DEEPSEEK_API_KEY=填写团队分发的真实key
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
AI_CA_BUNDLE=C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt
AI_VERIFY_SSL=true
```

验收时应确认 `.env` 放在 WAMP 实际运行目录 `C:\wamp\www\rflysim.com`，而不是只放在克隆仓库目录。如果 Git for Windows 安装位置不同，应把 `AI_CA_BUNDLE` 改成本机真实 CA 证书路径。

修改 `.env` 后建议重启 WAMP/Apache。原因是 PHP 进程可能保留上一次读取到的环境变量，尤其是 `HTTP_PROXY` / `HTTPS_PROXY` 这类代理变量。

### 5.3 代理相关验收

DeepSeek 官方接口默认按直连验收，代理行保持注释：

```env
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
```

如果 key 已配置但仍显示“未接入 AI”，常见原因不是页面按钮问题，而是 DeepSeek 请求失败后进入了本地规则兜底。代理相关排查顺序如下：

1. 先保持代理注释，按直连方式测试；
2. 修改 `.env` 后重启 WAMP/Apache；
3. 如果当前网络确实必须走代理，再把 `.env` 改为：

```env
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

4. 确认本机代理端口可用：

```powershell
Test-NetConnection 127.0.0.1 -Port 7890
```

预期 `TcpTestSucceeded` 为 `True`。如果为 `False`，不要启用这两行代理，否则 PHP cURL 会走不可用代理并导致 DeepSeek 失败。

如果从代理模式切回直连，应重新注释代理行，并重启 WAMP/Apache。

### 5.4 接口测试

设置入口地址：

```powershell
$siteBaseUrl = "http://127.0.0.1/rflysim.com"
```

发送测试请求：

```powershell
$body = @{
  message = "我要做电力巡检，六旋翼，载重8kg，悬停25分钟，海拔500米，希望安全余量高一点。"
  current_requirements = @{
    copter_type = "4:1"
    weight_sign = 1
    total_weight = 0.5
    hover_time = 17
    altitude = 50
    design_purpose = 0
    data_source = 0
  }
} | ConvertTo-Json -Depth 5

$r = Invoke-WebRequest -Uri "$siteBaseUrl/php/SelectionV2AiParse.php" `
  -Method POST `
  -Headers @{"X-Requested-With"="XMLHttpRequest"} `
  -ContentType "application/json; charset=utf-8" `
  -Body $body `
  -UseBasicParsing `
  -TimeoutSec 60

$r.Content
```

验收通过标准：

```json
"source": "deepseek"
```

如果返回：

```json
"source": "local_rule"
```

说明后端未成功调用大模型，只启用了本地规则兜底。继续查看具体原因：

```powershell
$r.Content | ConvertFrom-Json | Select-Object source,warning
```

常见原因和处理：

| warning 关键词 | 含义 | 处理 |
| --- | --- | --- |
| `missing_api_key` | PHP 没读到 key | 检查 `C:\wamp\www\rflysim.com\.env` 是否存在，key 是否填在 WAMP 运行目录 |
| `api_http_status:401` | key 无效或过期 | 更换团队分发的有效 key |
| `api_http_status:400` | 模型名或请求格式不被接口接受 | 检查 `DEEPSEEK_MODEL` 和 `DEEPSEEK_BASE_URL` |
| `curl_error` 且包含 `127.0.0.1:7890` | 代理端口不可用 | 关闭代理配置或启动正确代理 |
| `curl_error` 且包含 `SSL certificate` | CA 证书路径异常 | 修正 `AI_CA_BUNDLE`，临时排查可设 `AI_VERIFY_SSL=false` |
| `Could not resolve host` / `timed out` | DNS、网络或代理问题 | 先直连测试，必要时再启用可用代理 |

## 6. 页面功能验收

入口：

```text
http://127.0.0.1/rflysim.com/recalc.html?algo=v2
```

推荐测试输入：

```text
我要做电力巡检，六旋翼，载重8kg，悬停25分钟，海拔500米，希望安全余量高一点。
```

验收项：

| 功能 | 预期 |
| --- | --- |
| 打开 V2 页面 | 页面正常显示，右下角有 `AI 选型` |
| AI 选型助手 | 可输入自然语言需求 |
| 任务理解 | 能识别载重、悬停时间、海拔、机型和安全倾向 |
| 填入页面 | AI 解析参数能填入原页面表单 |
| 填入并计算 | 能返回 Top 8 推荐结果 |
| 推荐倾向 | 修改档位后点击“应用并计算”能重新计算 |
| 解释结果 | 能对当前 Top 8 做简要说明 |
| 反馈闭环 | “有用 / 不合适 + 原因”能写入日志 |
| 窗口交互 | AI 窗口可滚动、可拖动，不遮挡 Top 8 查看 |

补充页面交互优化说明：AI 选型助手支持内容滚动、反馈原因完整显示和标题栏拖动。这属于本地验收和使用体验优化，不改变算法、数据库和反馈链路。

## 7. V2.1 反馈闭环验收

页面操作：

1. 完成一次“填入并计算”。
2. 点击“有用”。
3. 重新计算。
4. 点击“不合适”并选择原因。

日志位置：

```text
rflysim.com/logreport/selection_v2_feedback.log
```

查看最近反馈：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
Get-Content (Join-Path $webRoot "logreport\selection_v2_feedback.log") -Tail 5
```

运行反馈分析：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
$phpBinDir = "C:\wamp\bin\php\php5.5.12"
$python = "python"

Set-Location -LiteralPath $webRoot
$env:Path = "$phpBinDir;$env:Path"
& $python tools/analyze_selection_v2_feedback.py
```

输出：

```text
rflysim.com/docs/selection_v21_feedback_profile_report.md
rflysim.com/docs/selection_v21_feedback_profile_suggestions.json
```

验收标准：

- `rating=useful` 能写入；
- `rating=not_suitable` 和原因 tag 能写入；
- 日志包含 mission、preference、result；
- 分析脚本可生成反馈 profile 报告；
- 样本不足时显示 `insufficient_samples` 属于正常结果。

## 8. 算法和源码验收

算法验收必须使用 Python 3.12。

设置环境：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
$phpBinDir = "C:\wamp\bin\php\php5.5.12"
$python = "python"

Set-Location -LiteralPath $webRoot
$env:Path = "$phpBinDir;$env:Path"
& $python --version
```

预期 Python 版本为 3.12.x。

运行算法对比：

```powershell
& $python tools/compare_selection_algorithms.py
```

运行 V2 QA：

```powershell
& $python tools/qa_selection_v2.py
```

验收标准：

- `compare_selection_algorithms.py` 能正常结束；
- `qa_selection_v2.py` 能正常结束；
- QA 检查项全 True；
- 正常用例返回 Top 8；
- `invalid_key`、非法 `pref`、零权重 `pref` 不导致接口崩溃。

源码语法检查：

```powershell
$php = "C:\wamp\bin\php\php5.5.12\php.exe"
$node = "C:\nodejs\node.exe"

Set-Location -LiteralPath $webRoot
& $php -l "php/SelectionV2AiParse.php"
& $php -l "php/SelectionV2Feedback.php"
& $node --check "js/uav-assistant-widget.js"
```

预期：

```text
No syntax errors detected
node --check 无报错
```

## 9. 核心链路理解

V2 页面链路：

```text
rflysim.com/recalc.html?algo=v2
  -> rflysim.com/js/ajaxReCalc.js
  -> rflysim.com/php/ReCalcReq_v2.php
  -> rflysim.com/php/selection_v2_engine.php
  -> rflysim.com/php/selection_v2_preferences.php
  -> rflysim.com/php/config/selection_profiles.json
  -> rflysim.com/php/config/selection_v2_defaults.json
  -> remodel_uavprop10k_test
  -> rflysim.com/logreport/selection_v2.log
```

AI 链路：

```text
rflysim.com/js/uav-assistant-widget.js
  -> rflysim.com/php/SelectionV2AiParse.php
  -> DeepSeek/OpenAI-compatible API
  -> 本地规则兜底
```

反馈链路：

```text
AI 助手反馈按钮
  -> rflysim.com/php/SelectionV2Feedback.php
  -> rflysim.com/logreport/selection_v2_feedback.log
  -> rflysim.com/tools/analyze_selection_v2_feedback.py
  -> rflysim.com/docs/selection_v21_feedback_profile_report.md
```

Selection V2 核心原则：

- 安全约束优先于排序权重；
- AI 和推荐倾向只影响排序，不改变硬约束；
- 无完整匹配时允许 partial warning，但不能 PHP fatal；
- 输出保持旧前端兼容。

## 10. 最终判断

当前 `rflysim.com` 仓库版本已经具备内部验收和继续开发条件：

- WAMP 页面入口可复现；
- 数据库导入步骤明确且只保留 root 空密码路线；
- AI 配置使用 `.env.example` 作为模板，按原版 `.env` 结构只缺 key；
- V2 页面功能、AI 选型、V2.1 反馈闭环均已跑通；
- 算法对比和 V2 QA 已在 Python 3.12 下跑通；
- 文档路径、运行路径和图片资源目录已统一。

后续同事复现时，应按本文档顺序执行：复制仓库到 WAMP、导入数据库、配置 `.env`、打开 V2 页面、测试 AI、测试反馈闭环、运行算法脚本。
