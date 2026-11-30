# FlyEval 新版本 V2/V2.1 网站使用说明

本文说明 FlyEval/RflySim 多旋翼动力选型网站 Selection V2/V2.1 的本地运行、数据库准备、AI 选型和反馈闭环使用方法。本文面向从 Gitea 拉取 `rflysim.com` 仓库后，在本机 WAMPServer 中使用网站的同事。

## 0. 路径约定

本文档所在位置：

```text
rflysim.com/docs/flyeval_selection_v2_user_guide_zh.md
```

配套验收文档：

```text
rflysim.com/docs/selection_v2_acceptance_report_zh.md
```

配图建议统一放在：

```text
rflysim.com/docs/assets/selection_v2/
```

两个文档共用同一个图片目录即可。

本文后续命令默认使用以下路径，便于直接复制运行：

| 路径 | 含义 |
| --- | --- |
| `C:\zzy_test\rflysim.com` | 从 Gitea 拉取的 `rflysim.com` 仓库目录示例。每个人克隆位置可以不同，如果不是这个目录，把命令里的 `$repoRoot` 改成自己的仓库目录即可。 |
| `C:\wamp` | WAMPServer 安装目录。建议安装到 C 盘根目录，避免路径过深或中文路径导致 PHP/MySQL 工具不好找。 |
| `C:\wamp\www\rflysim.com` | 浏览器实际访问的网站运行目录。后文默认网站文件放在这里。 |
| `http://127.0.0.1/rflysim.com` | 本机网站基础地址。 |
| `C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe` | WAMP 自带 MySQL 命令行工具。 |
| `C:\wamp\bin\php\php5.5.12` | WAMP 自带 PHP 目录。 |

本文默认 MySQL 使用：

```text
root / 空密码
```

Python 相关脚本要求使用 Python 3.12。不同电脑的 Python 安装路径可能不同，文档中用 `$python = "python"` 表示命令行里能直接调用 Python 3.12；如果本机 `python` 不是 3.12，请把 `$python` 改成本机 Python 3.12 的完整路径，例如：

```powershell
$python = "C:\Users\你的用户名\AppData\Local\Programs\Python\Python312\python.exe"
```

检查 Python 版本：

```powershell
& $python --version
```

预期为 `Python 3.12.x`。

## 1. 版本入口

旧版本入口：

```text
http://127.0.0.1/rflysim.com/recalc.html
```

Selection V2/V2.1 入口：

```text
http://127.0.0.1/rflysim.com/recalc.html?algo=v2
```

V2.1 没有单独 URL。它是在 V2 页面上增加用户反馈闭环，因此使用和测试时仍进入 `recalc.html?algo=v2`。

## 2. WAMP 安装和本地启动

### 2.1 安装 WAMPServer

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
3. 安装路径建议选择：

```text
C:\wamp
```

4. 安装完成后启动 WAMPServer；
5. 右下角 WAMP 图标应变为绿色。

如果图标不是绿色，通常是 Apache 或 MySQL 没有启动。常见原因是 80 端口被占用，可先关闭 IIS、其他 Apache/Nginx、部分代理软件或占用 80 端口的服务后重启 WAMP。

### 2.2 复制仓库到 WAMP 运行目录

从 Gitea 拉取 `rflysim.com` 仓库。本文以以下仓库目录为例：

```text
C:\zzy_test\rflysim.com
```

如果同事克隆到了其他位置，把下面命令中的 `$repoRoot` 改成自己的仓库目录即可。网站运行目录建议固定为：

```text
C:\wamp\www\rflysim.com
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
- 浏览器访问的是 `C:\wamp\www\rflysim.com`，不是 `C:\zzy_test\rflysim.com`；
- 如果后续在仓库目录修改代码、文档或新增数据库文件，需要重新执行上面的 `robocopy`，把变更同步到 WAMP 运行目录；
- 复制时不复制 `.git`，避免把 WAMP 运行目录当作提交目录；
- 复制时不覆盖 `.env`，避免把本机 AI key 或代理配置误覆盖。

复制后应满足：

```text
C:\wamp\www\rflysim.com\recalc.html
C:\wamp\www\rflysim.com\php
C:\wamp\www\rflysim.com\js
C:\wamp\www\rflysim.com\css
C:\wamp\www\rflysim.com\数据库备份
```

检查命令：

```powershell
Test-Path "C:\wamp\www\rflysim.com\recalc.html"
Test-Path "C:\wamp\www\rflysim.com\php"
Test-Path "C:\wamp\www\rflysim.com\js"
Test-Path "C:\wamp\www\rflysim.com\css"
```

预期四行均为 `True`。

### 2.3 打开页面

启动 WAMPServer，确认 WAMP 图标为绿色。先访问：

```text
http://127.0.0.1/
```
![WAMP官网](assets/selection_v2/wampserver.png)

能打开 WAMP 首页后，再访问旧入口：

```text
http://127.0.0.1/rflysim.com/recalc.html
```
![flyeval旧入口](assets/selection_v2/flyeval_old.png)

最后访问 V2/V2.1：

```text
http://127.0.0.1/rflysim.com/recalc.html?algo=v2
```
![flyeval新入口](assets/selection_v2/flyeval_V2.png)

如果 Apache 不是 80 端口，例如 8080，则使用：

```text
http://127.0.0.1:8080/rflysim.com/recalc.html?algo=v2
```

## 3. 数据库准备

数据库名：

```text
bdm258386620_db
```

当前最终版数据包位置：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706
```

当前最终网站必需导入两个 SQL，并保留一个评估页直接读取的 CSV：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\sql\bdm258386620_db.sql
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\sql\remodel_uavprop10k_test.sql
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\data\UAVProp-10K.imputed_backup_clean.csv
```

### 3.1 设置并检查路径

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
![数据库路径](assets/selection_v2/test_path.png)

预期以上各行均为 `True`。如果 `$dbPackage`、`$testSql` 或 `$uavpropCsv` 对应结果为 `False`，说明最终版数据包不完整。先重新同步仓库到 WAMP：

```powershell
robocopy $repoRoot $webRoot /E /XD .git logreport /XF .env .env.backup_* *.backup_* Thumbs.db /R:1 /W:1
```

同步后再次检查：

```powershell
Test-Path $dbPackage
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

### 3.2 创建数据库

检查 MySQL 命令是否可用：

```powershell
& $mysql --version
& $mysql -u root -e "SELECT VERSION();"
```

创建数据库：

```powershell
& $mysql -u root -e "DROP DATABASE IF EXISTS bdm258386620_db; CREATE DATABASE bdm258386620_db DEFAULT CHARACTER SET utf8;"
```

### 3.3 导入基础库和最终逆向组合表

导入基础库。该 SQL 文件较大，执行时一段时间没有输出是正常现象：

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

正常情况下导入命令没有明显输出，回到 PowerShell 提示符表示执行完成。如果出现“系统找不到指定的路径”，优先回到 3.1 重新检查 `$mysql`、`$baseSql`、`$testSql`、`$uavpropCsv`。

### 3.4 检查导入结果

```powershell
& $mysql -u root -e "USE bdm258386620_db; SELECT COUNT(*) AS motor_rows FROM motor; SELECT COUNT(*) AS propeller_rows FROM propeller; SELECT COUNT(*) AS esc_rows FROM esc; SELECT COUNT(*) AS battery_rows FROM battery; SELECT COUNT(*) AS test_rows FROM remodel_uavprop10k_test;"
```

预期：

```text
motor / propeller / esc / battery：均大于 0
remodel_uavprop10k_test：约 2235 行
```
![数据库检查](assets/selection_v2/test.png)

## 4. AI 选型配置

AI 选型通过同源 PHP 接口完成，不需要单独启动 5000 端口服务：

```text
rflysim.com/php/SelectionV2AiParse.php
```

前端调用该接口后，后端会先尝试访问 DeepSeek；如果 DeepSeek 调用失败，接口仍会返回可用参数，但 `source` 会变成 `local_rule`，页面会提示“已用后端本地规则解析”。这表示页面没有坏，只是当前没有真正用到大模型。

### 4.1 配置 `.env`

配置文件必须放在浏览器实际访问的网站根目录：

```text
C:\wamp\www\rflysim.com\.env
```

不要只放在克隆仓库目录。如果页面通过 `http://127.0.0.1/rflysim.com/recalc.html?algo=v2` 打开，则 PHP 读取的是 WAMP 运行目录中的：

```text
C:\wamp\www\rflysim.com\.env
```

从模板复制：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
Copy-Item -LiteralPath (Join-Path $webRoot ".env.example") -Destination (Join-Path $webRoot ".env") -Force
```

`.env.example` 已参考原版 `.env` 生成，仅清空 `DEEPSEEK_API_KEY`。编辑 `C:\wamp\www\rflysim.com\.env`，填入团队分发的真实 key：

```env
DEEPSEEK_API_KEY=填写团队分发的真实key
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
AI_CA_BUNDLE=C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt
AI_VERIFY_SSL=true
```

检查 CA 证书路径是否存在：

```powershell
Test-Path "C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt"
```

预期为 `True`。如果返回 `False`，说明 Git for Windows 安装位置不同，或本机没有这个证书文件，应把 `AI_CA_BUNDLE` 改为本机实际 CA 证书路径。修改 `.env` 后建议重启 WAMP/Apache，避免 PHP 进程继续使用旧环境变量。

### 4.2 代理配置原则

DeepSeek 官方接口一般可以直连，默认保持代理行被注释：

```env
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
```

如果同事机器显示“未接入 AI”或接口返回 `source=local_rule`，但 key 已经填写，先按默认直连方式测试。只有在当前网络确实必须通过本机代理访问外网时，才临时改成：

```env
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

启用代理前先确认代理软件已启动，并且端口可用：

```powershell
Test-NetConnection 127.0.0.1 -Port 7890
```

预期 `TcpTestSucceeded` 为 `True`。如果代理软件未启动、端口不是 7890，或者代理环境不可用，PHP cURL 会强制走错误代理，DeepSeek 调用会失败，页面就会退回本地规则。

如果之前启用过代理，后来改回直连，应把两行代理重新注释掉，并重启 WAMP/Apache：

```env
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
```

### 4.3 接口测试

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

真正接入大模型时应看到：

```json
"source": "deepseek"
```
![AI检查](assets/selection_v2/deepseek_test.png)

如果看到：

```json
"source": "local_rule"
```

继续查看返回里的 `warning` 字段：

```powershell
$r.Content | ConvertFrom-Json | Select-Object source,warning
```

常见 `warning` 含义：

| warning 关键词 | 含义 | 处理 |
| --- | --- | --- |
| `missing_api_key` | PHP 没读到 key | 检查 `C:\wamp\www\rflysim.com\.env` 是否存在，key 是否填在 WAMP 运行目录 |
| `api_http_status:401` | key 无效或过期 | 更换团队分发的有效 key |
| `api_http_status:400` | 模型名或请求格式不被接口接受 | 检查 `DEEPSEEK_MODEL` 和 `DEEPSEEK_BASE_URL` |
| `curl_error` 且包含 `127.0.0.1:7890` | 代理端口不可用 | 关闭代理配置或启动正确代理 |
| `curl_error` 且包含 `SSL certificate` | CA 证书路径异常 | 修正 `AI_CA_BUNDLE`，临时排查可设 `AI_VERIFY_SSL=false` |
| `Could not resolve host` / `timed out` | DNS、网络或代理问题 | 先直连测试，必要时再启用可用代理 |

## 5. V2 常规选型流程

打开：

```text
http://127.0.0.1/rflysim.com/recalc.html?algo=v2
```

手动选型流程：

1. 选择多旋翼类型。
2. 选择重量类型。
3. 输入重量、悬停时间、海拔。
4. 选择设计目的。
5. 选择数据库。
6. 点击“逆向求解”或在 V2 推荐倾向区点击“应用并计算”。

V2 会返回 Top 8 推荐结果，结果表格保持旧版本格式，便于兼容原页面。

## 6. 推荐倾向面板

V2 新增五类推荐倾向：

| 倾向 | 作用 |
| --- | --- |
| 续航时间 | 更偏向长悬停、长航时 |
| 载荷能力 | 更偏向可带更多任务载荷 |
| 能耗效率 | 更偏向低电流、低功耗组合 |
| 安全余量 | 更偏向电流和推力留有余量 |
| 整机轻量 | 更偏向较轻的动力组合 |

每类倾向有五档：

```text
不参与 / 低 / 中 / 高 / 优先
```

这些设置只影响推荐排序，不覆盖安全约束。

这里的 `profile` 可以理解为一组推荐倾向预设，会根据设计目的给出默认权重；它只改变排序偏好，不改变电流、推力、安全余量等硬约束。

常用按钮：

| 按钮 | 用法 |
| --- | --- |
| 恢复用途默认 | 根据设计目的恢复默认 profile |
| AI/任务推荐倾向 | 根据当前任务参数自动给出倾向 |
| 应用并计算 | 使用当前倾向重新计算 Top 8 |

![推荐倾向](assets/selection_v2/recommend.png)

## 7. AI 选型助手

右下角点击：

```text
AI 选型
```

示例输入：

```text
我要做电力巡检，六旋翼，载重8kg，悬停25分钟，海拔500米，希望安全余量高一点。
```

AI 助手会生成：

- 任务理解卡片；
- 当前推荐倾向；
- 可填入页面的参数；
- 可直接触发计算的按钮。

按钮说明：

| 按钮 | 作用 |
| --- | --- |
| 填入页面 | 只把 AI 解析出的参数填入页面，不计算 |
| 填入并计算 | 填入参数并使用 Selection V2 直接计算 |
| 解释结果 | 对当前 Top 8 结果做简要解释 |
| 清空对话 | 清空当前 AI 助手状态 |
| 拖动标题栏 | 移动 AI 选型助手窗口，便于查看页面中的 Top 8 结果 |

AI 选型助手窗口支持内容滚动和标题栏拖动。完成“填入并计算”后，可以把窗口拖到不遮挡结果表格的位置，再查看页面上的 Top 8 推荐。

![AI选型助手](assets/selection_v2/AI_select.png)

## 8. V2.1 反馈闭环

完成一次推荐后，AI 助手底部会出现：

```text
这组推荐有用吗？
有用 / 不合适
```

点击“有用”会记录：

```text
rating = useful
tags = ["top_results_ok"]
```

点击“不合适”后可选择原因：

| 页面原因 | 日志标签 |
| --- | --- |
| 想要更长续航 | `more_endurance` |
| 想要更大载重 | `more_payload` |
| 想要更保守 | `more_safety` |
| 想要更轻 | `more_lightweight` |
| 首选不合理 | `top1_unreasonable` |
| 结果太少 | `too_few_results` |

![AI反馈](assets/selection_v2/AI_repo.png)

反馈写入：

```text
rflysim.com/logreport/selection_v2_feedback.log
```

如果第一次使用时没有 `logreport` 目录，先创建目录：

```powershell
New-Item -ItemType Directory -Force "C:\wamp\www\rflysim.com\logreport"
```

查看最近反馈：

```powershell
$webRoot = "C:\wamp\www\rflysim.com"
Get-Content (Join-Path $webRoot "logreport\selection_v2_feedback.log") -Tail 5
```

## 9. 反馈分析

V2.1 当前不是在线学习。它的闭环是：

```text
用户反馈
  -> selection_v2_feedback.log
  -> analyze_selection_v2_feedback.py
  -> profile_delta 建议
  -> 后续人工评审或阶段 14 接入
```

运行分析：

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
![AI闭环](assets/selection_v2/AI_feedback.png)

如果报告显示 `insufficient_samples`，这是正常的，表示样本量不足，不建议让反馈直接影响动态推荐。

## 10. 常见问题

### 页面打不开或页面没有更新

先访问 WAMP 首页：

```text
http://127.0.0.1/
```

再检查项目目录是否为：

```text
C:\wamp\www\rflysim.com\recalc.html
```

不要多一层 `rflysim.com`。

如果已经复制了新代码，但页面没有 AI 选型按钮，或按钮行为仍是旧版本，先在浏览器按 `Ctrl+F5` 强制刷新，避免浏览器继续使用旧 JS/CSS 缓存。

### MySQL root 不是空密码

如果执行 MySQL 命令时提示 `Access denied for user 'root'@'localhost'`，说明本机 MySQL root 不是空密码。本文档默认使用 WAMP 的 `root / 空密码` 路线。建议使用 WAMP 默认 MySQL，或将 root 密码恢复为空；如果必须保留本机 root 密码，需要同步修改 `rflysim.com/php/mysql.class.php` 中的数据库连接配置后再使用网站。

### Top 8 不显示

优先检查数据库：

```powershell
$mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe"
& $mysql -u root -e "USE bdm258386620_db; SHOW TABLES LIKE 'remodel_uavprop10k%';"
```

确认 `remodel_uavprop10k_test` 已导入。

### AI 没有用到大模型

如果页面提示“已用后端本地规则解析”或接口返回 `source=local_rule`，说明 DeepSeek 调用失败后进入了兜底规则。按第 4 节测试接口，并重点检查：

- `C:\wamp\www\rflysim.com\.env` 是否放在 WAMP 运行目录，而不是只放在克隆仓库目录；
- `DEEPSEEK_API_KEY` 是否填写且有效；
- 默认是否保持代理行注释；
- 如果必须走代理，`127.0.0.1:7890` 是否真的可连接；
- 修改 `.env` 后是否已重启 WAMP/Apache；
- `AI_CA_BUNDLE` 路径是否正确。

### 反馈没有记录

检查目录是否存在且可写：

```powershell
New-Item -ItemType Directory -Force "C:\wamp\www\rflysim.com\logreport"
Test-Path "C:\wamp\www\rflysim.com\logreport"
```

预期为 `True`。然后检查接口：

```text
rflysim.com/php/SelectionV2Feedback.php
```

## 11. 使用边界

新版 FlyEval 并不是把旧网站完全替换，而是在旧页面上增加灰度入口。V2 解决“推荐算法和排序偏好可配置”的问题；V2.1 解决“用户反馈能记录并形成后续 profile 调整依据”的问题。

当前边界：

- V2/V2.1 入口仍是灰度入口；
- 旧入口和旧算法保留；
- AI 和推荐倾向只影响排序，不改安全约束；
- V2.1 反馈当前只进入离线分析，不实时修改推荐结果。
