# FlyEval 新站点本地部署与使用说明

本文面向接手 FlyEval 网站的新同事，目标是从源码、数据库和数据文件开始，在本机 WAMPServer 中完整复现当前 FlyEval 新站点。

当前正式站点位于 `flyeval_new` 目录，页面分为三条主线：

| 模块 | 正式入口 | 说明 |
| --- | --- | --- |
| 原版正向 | `http://127.0.0.1/rflysim.com/flyeval_new/index.html` | 保留官网原版正向页面、原正向数据库和原正向算法。 |
| 评估 | `http://127.0.0.1/rflysim.com/flyeval_new/eval.html` | 新评估页，使用逆向整理库、补齐后的厂商测试集和补充估算算法，输出基本信息、详细信息、控制模型、新闻与文档；算法见 [评估页面输出参数与算法说明](flyeval_eval_algorithm_zh.md)。 |
| 设计 | `http://127.0.0.1/rflysim.com/flyeval_new/design.html` | 新逆向设计页，已集成 AI 选型助手；正式导航不再暴露旧的 `设计 AI Beta`；算法见 [设计页面逆向选型算法说明](flyeval_design_algorithm_zh.md)。 |

旧根目录页面，例如 `index_v2.html`、`recalc.html?algo=v2`，属于历史 V2 验证入口，不是当前新站点主入口。部署、验收和新开发默认以 `flyeval_new` 为准。

## 1. 路径约定

本文用以下路径举例。新同事本机路径可以不同，但含义要保持一致。

| 变量 | 示例路径 | 含义 |
| --- | --- | --- |
| `$repoRoot` | `C:\zzy_test\rflysim.com` | 从 Gitea 拉取的源码仓库。 |
| `$webRoot` | `C:\wamp\www\rflysim.com` | WAMP 实际提供 HTTP 服务的网站目录。 |
| `$siteRoot` | `C:\wamp\www\rflysim.com\flyeval_new` | 当前 FlyEval 新站点运行目录。 |
| `$dbPackage` | `C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706` | 当前最终版数据库与数据文件归档包。 |
| 数据库名 | `bdm258386620_db` | PHP 代码固定连接的 MySQL 数据库。 |

注意：浏览器访问的是 `$webRoot` 下的文件，不是 `$repoRoot`。在仓库里改完代码或文档后，必须同步到 `$webRoot`，浏览器才会看到变化。

## 2. 环境要求

当前代码使用旧版 PHP 的 `mysql_*` API，建议使用仓库自带 WAMPServer 版本：

| 组件 | 版本 |
| --- | --- |
| WAMPServer | 2.5 |
| Apache | 2.4.9 |
| MySQL | 5.6.17 |
| PHP | 5.5.12 |

不要直接换成 PHP 7/8 环境，否则 `mysql_connect`、`mysql_query` 等函数会不可用，需要额外改造代码。

仓库中的安装包位置：

```text
C:\zzy_test\rflysim.com\数据库备份\wamp_2.5_XiaZaiBa.zip
```

## 3. 安装 WAMPServer

1. 解压 `wamp_2.5_XiaZaiBa.zip`。
2. 运行压缩包内的 `wampserver2.5-Apache-2.4.9-Mysql-5.6.17-php5.5.12-32b.exe`。
![WAMP安装](assets/selection_v2/wamp_setup0.png)
3. 安装路径建议选择 `C:\wamp`。
![WAMP安装1](assets/selection_v2/WAMP_setup.png)
4. 启动 WAMPServer。
5. 确认右下角 WAMP 图标为绿色。
![WAMP图标](assets/selection_v2/WAMP.png)

如果图标不是绿色，通常是 Apache 或 MySQL 没有启动。优先检查 80 端口是否被 IIS、其他 Apache/Nginx、代理软件或其他服务占用。

## 4. 部署源码到 WAMP

在 PowerShell 中执行：

```powershell
$repoRoot = "G:\rflysim.com"
$webRoot = "C:\wamp\www\rflysim.com"
$siteRoot = Join-Path $webRoot "flyeval_new"

New-Item -ItemType Directory -Force $webRoot
robocopy $repoRoot $webRoot /E /XD .git .data logreport /XF .env .env.backup_* *.backup_* Thumbs.db /R:1 /W:1
New-Item -ItemType Directory -Force (Join-Path $siteRoot "logreport")
```

说明：

- `robocopy` 返回码 `0` 到 `7` 通常都表示复制完成或仅有差异复制，不等同于失败。
- `.env` 不随同步覆盖，避免把本机 AI API Key 或代理配置误覆盖到他人环境。
- `logreport` 目录需要手动创建。选型日志和反馈日志只有在该目录存在且可写时才会写入。

![路径检查](assets/selection_v2/data_copy1.png)
![路径检查](assets/selection_v2/data_copy2.png)
复制后检查关键文件：

```powershell
Test-Path "$siteRoot\index.html"
Test-Path "$siteRoot\eval.html"
Test-Path "$siteRoot\design.html"
Test-Path "$siteRoot\php\mysql.class.php"
Test-Path "$siteRoot\data\UAVProp-10K.imputed_backup_clean.csv"
Test-Path "$siteRoot\logreport"
```

以上结果都应为 `True`。
![路径检查](assets/selection_v2/test_path_new.png)

## 5. 源码一致性检查

当前正式导航只应包含“首页、评估、设计、课程、下载、联系”等入口，不应再出现 `设计 AI Beta`。

部署前建议检查源码：

```powershell
rg -n "design_ai_beta|uiDesignAiBetaText" "$repoRoot\flyeval_new\index.html" "$repoRoot\flyeval_new\eval.html" "$repoRoot\flyeval_new\design.html"
```

预期结果：正式部署版本中不应有输出。

如果有输出，说明你拿到的是旧源码，或者维护者曾在 WAMP 运行目录中直接修复但尚未回写仓库。此时不要直接覆盖当前可用站点，应先把最新源码同步回仓库后再部署。

运行目录也可用同样命令检查：

```powershell
rg -n "design_ai_beta|uiDesignAiBetaText" "$webRoot\flyeval_new\index.html" "$webRoot\flyeval_new\eval.html" "$webRoot\flyeval_new\design.html"
```

## 6. 数据库导入

PHP 连接配置在：

```text
C:\wamp\www\rflysim.com\flyeval_new\php\mysql.class.php
```

默认配置：

```text
host: localhost
user: root
password: 空
database: bdm258386620_db
charset: utf8
```

当前最终版数据包统一放在：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706
```

当前新站点必需文件如下：

| 文件 | 是否必需 | 用途 |
| --- | --- | --- |
| `sql\bdm258386620_db.sql` | 必需 | 原官网基础库，原版正向页面使用 `motor`、`propeller`、`esc`、`battery` 等原表。 |
| `sql\remodel_uavprop10k_test.sql` | 必需 | 新逆向设计和评估页使用的整理后动力系统组合表。 |
| `data\UAVProp-10K.imputed_backup_clean.csv` | 必需 | 评估页直接读取的补齐厂商测试曲线 CSV，不导入 MySQL。 |
| `data\flyeval_battery_model_profiles.csv` | 归档 | 从当前评估页四类电池模型导出的归档 CSV；当前算法仍以 `EnduranceEval.php` 内置模型为准。 |
| `config\selection_profiles.json` | 必需 | 新逆向设计页评分 profile 配置。 |
| `config\selection_v2_defaults.json` | 必需 | 新逆向设计页默认权重和约束配置。 |
| `docs\flyeval_eval_algorithm_zh.md` | 文档 | 评估页输出参数、公式和估算方法说明。 |
| `docs\flyeval_design_algorithm_zh.md` | 文档 | 设计页逆向选型流程、评分和输出字段说明。 |

数据库口径确认：

- 原版正向页使用 `bdm258386620_db.sql` 中的原官网正向表。
- 设计页和评估页使用 `remodel_uavprop10k_test.sql` 中的 `remodel_uavprop10k_test` 表。
- 评估页没有额外隐藏 SQL 数据库；除 MySQL 表外，它还依赖 `UAVProp-10K.imputed_backup_clean.csv` 和 `EnduranceEval.php` 中的四类电池模型。
- `forward_v2_derived_from_remodel.sql` 中的 `*_v2_merged` 表不属于当前最终网站默认依赖，不需要导入。
- `remodel_uavprop10k_stage.sql` 是数据整理中间表，当前页面不直接查询，不作为最终部署必需项。

执行导入：

```powershell
$repoRoot = "C:\zzy_test\rflysim.com"
$dbPackage = Join-Path $repoRoot "数据库备份\FlyEval_Final_Database_20260706"
$mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe"

$baseSql = Join-Path $dbPackage "sql\bdm258386620_db.sql"
$testSql = Join-Path $dbPackage "sql\remodel_uavprop10k_test.sql"
$uavpropCsv = Join-Path $dbPackage "data\UAVProp-10K.imputed_backup_clean.csv"
$profilesJson = Join-Path $dbPackage "config\selection_profiles.json"
$defaultsJson = Join-Path $dbPackage "config\selection_v2_defaults.json"

Test-Path $mysql
Test-Path $dbPackage
Test-Path $baseSql
Test-Path $testSql
Test-Path $uavpropCsv
Test-Path $profilesJson
Test-Path $defaultsJson
```

以上应全部为 `True`。
![SQL文件检查](assets/selection_v2/test_sql.png)

推荐直接执行最终包内的导入脚本：

```powershell
$dbPackage = "C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706"
& (Join-Path $dbPackage "import_final_database.ps1")
```

`import_final_database.ps1` 是“最终版数据库导入与运行数据恢复脚本”。它用于在已经安装好 WAMP、并且网站源码已经复制到 WAMP 运行目录之后，快速恢复当前最终版网站依赖的数据。

脚本默认参数：

| 参数 | 默认值 | 含义 |
| --- | --- | --- |
| `$Mysql` | `C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe` | 本机 MySQL 命令行程序路径。 |
| `$WebRoot` | `C:\wamp\www\rflysim.com` | WAMP 运行目录中的网站根目录。 |
| `$Database` | `bdm258386620_db` | PHP 代码连接的 MySQL 数据库名。 |

默认执行方式适用于本文推荐的 WAMP 2.5 路径。如果 MySQL 或网站目录不同，可以显式传参：

```powershell
& (Join-Path $dbPackage "import_final_database.ps1") `
  -Mysql "D:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe" `
  -WebRoot "D:\wamp\www\rflysim.com" `
  -Database "bdm258386620_db"
```

该脚本会完成以下工作：

- 创建 `bdm258386620_db`。
- 导入 `sql\bdm258386620_db.sql` 和 `sql\remodel_uavprop10k_test.sql`。
- 把 `UAVProp-10K.imputed_backup_clean.csv`、`selection_profiles.json`、`selection_v2_defaults.json` 复制到 WAMP 运行目录。
- 导入完成后查询 `motor`、`propeller`、`esc`、`battery`、`remodel_uavprop10k_test` 的行数，用于快速确认数据库是否恢复成功。

该脚本不会完成以下工作：

- 不安装 WAMPServer。
- 不启动 Apache 或 MySQL 服务。
- 不复制整个网站源码到 `C:\wamp\www\rflysim.com`。
- 不创建或修改 `.env`，也不配置 AI API Key、代理或证书。
- 不修改 `php\mysql.class.php` 中的数据库账号密码。如果本机 MySQL root 有密码，需要手动调整脚本中的 MySQL 调用方式，或按下方手动导入命令执行。

因此，当前部署流程不是从零开始的一键安装。推荐顺序是：先按第 4 节部署源码到 WAMP，再执行 `import_final_database.ps1` 恢复 SQL、CSV 和配置文件，最后按第 11 节做本地验证。

如果需要手动导入，执行：

```powershell
& $mysql -u root -e "CREATE DATABASE IF NOT EXISTS bdm258386620_db DEFAULT CHARACTER SET utf8;"

$siteRoot = "C:\wamp\www\rflysim.com\flyeval_new"
New-Item -ItemType Directory -Force "$siteRoot\data", "$siteRoot\php\config"

$importBase = '"' + $mysql + '" -u root --default-character-set=utf8 bdm258386620_db < "' + $baseSql + '"'
cmd.exe /c $importBase

$importTest = '"' + $mysql + '" -u root --default-character-set=utf8 bdm258386620_db < "' + $testSql + '"'
cmd.exe /c $importTest

Copy-Item -LiteralPath $uavpropCsv -Destination "$siteRoot\data\UAVProp-10K.imputed_backup_clean.csv" -Force
Copy-Item -LiteralPath $profilesJson -Destination "$siteRoot\php\config\selection_profiles.json" -Force
Copy-Item -LiteralPath $defaultsJson -Destination "$siteRoot\php\config\selection_v2_defaults.json" -Force
```

旧文档中出现过的以下命令不再是最终部署必需步骤：

```powershell
# 非最终部署必需，仅历史追溯或旧 V2 验证时使用：
# 数据库备份\20260611\remodel_uavprop10k_stage.sql
# 数据库备份\20260611\forward_v2_derived_from_remodel.sql
```

`bdm258386620_db.sql` 文件较大，导入可能需要几分钟。若本机 MySQL 设置了 root 密码，需要在命令中改成 `-u root -p`。

导入后检查：

注意：如果你新开了一个 PowerShell 窗口，前面定义过的 `$mysql` 变量不会保留，必须先重新定义。建议直接复制下面这一整段执行。

```powershell
$mysql = "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe"
Test-Path $mysql

& $mysql -u root -N -e "USE bdm258386620_db; SELECT 'motor',COUNT(*) FROM motor; SELECT 'propeller',COUNT(*) FROM propeller; SELECT 'esc',COUNT(*) FROM esc; SELECT 'battery',COUNT(*) FROM battery; SELECT 'remodel_uavprop10k_test',COUNT(*) FROM remodel_uavprop10k_test;"
```

第一行 `Test-Path $mysql` 应返回 `True`。如果返回 `False`，说明 MySQL 安装路径不同，先用下面命令找到真实路径，再替换 `$mysql`：

```powershell
Get-ChildItem "C:\wamp\bin\mysql" -Recurse -Filter mysql.exe
```

只要每行数量大于 `0`，三类页面就具备基本数据条件。
![数据库导入](assets/selection_v2/data_imprt.png)

## 7. 补齐厂商测试集

评估页面除了 MySQL 表，还依赖补齐后的厂商测试 CSV：

```text
C:\wamp\www\rflysim.com\flyeval_new\data\UAVProp-10K.imputed_backup_clean.csv
```

该文件来自最终版数据库包：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\data\UAVProp-10K.imputed_backup_clean.csv
```

它来自原 `UAVProp-10K.csv` 的补齐备份，用于补充转速、扭矩、油门点等测试曲线信息。它不是 SQL 表，必须作为 CSV 文件放在 `flyeval_new\data` 下。

检查命令：

```powershell
Test-Path "C:\wamp\www\rflysim.com\flyeval_new\data\UAVProp-10K.imputed_backup_clean.csv"
```

结果应为 `True`。如果缺失，可从仓库重新同步：

```powershell
Copy-Item -LiteralPath "C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\data\UAVProp-10K.imputed_backup_clean.csv" -Destination "C:\wamp\www\rflysim.com\flyeval_new\data\UAVProp-10K.imputed_backup_clean.csv" -Force
```

最终包中还归档了当前评估页四类电池模型：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706\data\flyeval_battery_model_profiles.csv
```

该 CSV 用于记录和后续算法调用；当前网页运行时仍直接使用 `flyeval_new\php\EnduranceEval.php` 中的 `ee_battery_profile()`。

## 8. AI 选型助手配置

设计页的 AI 选型助手前端文件：

```text
flyeval_new\js\uav-assistant-widget.js
```

AI 解析接口：

```text
flyeval_new\php\SelectionV2AiParse.php
```

该接口会读取以下 `.env` 文件：

```text
C:\wamp\www\rflysim.com\flyeval_new\.env
C:\wamp\www\rflysim.com\.env
```

建议把配置放在站点根目录：

```powershell
Copy-Item -LiteralPath "C:\zzy_test\rflysim.com\.env.example" -Destination "C:\wamp\www\rflysim.com\.env" -Force
notepad "C:\wamp\www\rflysim.com\.env"
```

`.env.example` 当前字段：

```text
DEEPSEEK_API_KEY=
DEEPSEEK_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
AI_CA_BUNDLE=C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt
AI_VERIFY_SSL=true
```

配置说明：

- `DEEPSEEK_API_KEY` 留空时，AI 解析接口会退回本地规则解析，页面不会完全不可用，但自然语言理解能力会下降。
- 如果本机没有 Git for Windows 的 CA 文件，可删除 `AI_CA_BUNDLE` 或改成本机实际 CA 路径。
- 如果公司网络需要代理，可在 `.env` 中增加 `HTTP_PROXY`、`HTTPS_PROXY`。
- `.env` 不要提交到仓库，也不要用 `robocopy` 覆盖他人机器。

### 8.1 CA 证书配置

先检查 `.env.example` 默认的 Git for Windows CA 证书路径是否存在：

```powershell
Test-Path "C:\Program Files\Git\mingw64\etc\ssl\certs\ca-bundle.crt"
```

预期为 `True`。如果返回 `False`，说明 Git for Windows 安装位置不同，或本机没有该证书文件。此时推荐把 curl 官方维护的 Mozilla CA bundle 放到 WAMP 站点目录：

```powershell
$certDir = "C:\wamp\www\rflysim.com\certs"
$certPath = Join-Path $certDir "cacert.pem"

New-Item -ItemType Directory -Force $certDir
Invoke-WebRequest -Uri "https://curl.se/ca/cacert.pem" -OutFile $certPath -UseBasicParsing

Test-Path $certPath
Get-Item $certPath | Select-Object FullName,Length,LastWriteTime
```

下载后证书文件应位于：

```text
C:\wamp\www\rflysim.com\certs\cacert.pem
```

然后把 `C:\wamp\www\rflysim.com\.env` 改为：

```env
AI_CA_BUNDLE=C:\wamp\www\rflysim.com\certs\cacert.pem
AI_VERIFY_SSL=true
```

修改 `.env` 后建议重启 WAMP/Apache，避免 PHP 进程继续使用旧环境变量。

### 8.2 SSL 证书链报错处理

如果 AI 接口返回 `source=local_rule`，并且 `warning` 中包含：

```text
curl_error:SSL certificate problem: self signed certificate in certificate chain
```

说明页面已经请求到后端接口，但 PHP cURL 调用 DeepSeek 时 SSL 证书链校验失败，因此后端降级为本地规则解析。

本地开发和验收时，可临时修改 `.env` 排查：

```env
AI_CA_BUNDLE=C:\wamp\www\rflysim.com\certs\cacert.pem
AI_VERIFY_SSL=false
```

保存后重启 WAMP/Apache，再按第 8.4 节测试接口。如果返回 `source=deepseek`，说明 Key、接口地址和网络都正常，问题集中在 SSL 证书校验。该方式只建议用于本地排查，不建议长期作为正式配置。

长期使用建议保持：

```env
AI_CA_BUNDLE=C:\wamp\www\rflysim.com\certs\cacert.pem
AI_VERIFY_SSL=true
```

如果 `AI_VERIFY_SSL=false` 能返回 `source=deepseek`，但改回 `true` 后又变成 `local_rule`，并且 warning 仍是 `self signed certificate in certificate chain`，说明当前网络、代理软件或安全软件在 HTTPS 链路中使用了自己的根证书。需要把该根证书追加到 `cacert.pem`。

处理步骤：

1. 找到当前网络或代理软件的根证书。
   - 如果使用代理软件，通常在代理软件的证书、HTTPS、Root CA、CA Certificate 页面导出。
   - 如果是公司或校园网安全软件，应在该软件或 Windows 证书管理器中导出根证书。
   - 如果不确定来源，可先关闭代理、VPN 或安全代理，再测试 `AI_VERIFY_SSL=true` 是否恢复正常。
2. 将根证书导出为 Base-64 编码的 `.cer`、`.crt` 或 `.pem` 文件。文件内容应包含：

```text
-----BEGIN CERTIFICATE-----
...
-----END CERTIFICATE-----
```

3. 将导出的证书追加到：

```text
C:\wamp\www\rflysim.com\certs\cacert.pem
```

如果导出的文件是文本格式证书，例如 `C:\Users\用户名\Desktop\proxy-root-ca.pem`，可执行：

```powershell
$certPath = "C:\wamp\www\rflysim.com\certs\cacert.pem"
$rootCa = "C:\Users\用户名\Desktop\proxy-root-ca.pem"

Add-Content -LiteralPath $certPath -Value ""
Get-Content -LiteralPath $rootCa | Add-Content -LiteralPath $certPath
```

4. 确认 `.env` 为：

```env
AI_CA_BUNDLE=C:\wamp\www\rflysim.com\certs\cacert.pem
AI_VERIFY_SSL=true
```

5. 重启 WAMP/Apache，再按第 8.4 节测试接口。预期返回 `source=deepseek`。

如果导出的证书不是文本格式，打开后看不到 `BEGIN CERTIFICATE`，需要重新导出为 Base-64 编码格式后再追加。

### 8.3 代理配置

默认代理行保持注释：

```env
# disabled_local_proxy_20260611 HTTP_PROXY=http://127.0.0.1:7890
# disabled_local_proxy_20260611 HTTPS_PROXY=http://127.0.0.1:7890
```

如果本机网络必须走代理，再按实际代理端口启用：

```env
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
```

启用前先检查代理端口：

```powershell
Test-NetConnection 127.0.0.1 -Port 7890
```

预期 `TcpTestSucceeded` 为 `True`。如果为 `False`，不要启用代理行，否则 PHP cURL 会强制走错误代理，DeepSeek 调用会失败并退回本地规则。

如果之前启用过代理，后来改回直连，应把两行代理重新注释掉，并重启 WAMP/Apache。

### 8.4 测试 AI 接口

修改 `.env` 后，重启 WAMP/Apache，再测试当前新站点的 AI 解析接口：

```powershell
$body = @{
  message = "我要做电力巡检，六旋翼，载重8kg，悬停25分钟，海拔500米，希望安全余量高一点。"
  current_requirements = @{}
} | ConvertTo-Json -Depth 6

$r = Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1/rflysim.com/flyeval_new/php/SelectionV2AiParse.php" `
  -ContentType "application/json; charset=utf-8" `
  -Body $body

$r
```

![AI配置](assets/selection_v2/AI_success1.png)

结果判断：

- `source=deepseek`：已调用在线模型。
- `source=local_rule`：在线模型调用失败，后端使用本地规则兜底；继续看返回中的 `warning`。
- `missing_api_key`：PHP 没读到 Key，检查 `C:\wamp\www\rflysim.com\.env` 是否存在，Key 是否填在 WAMP 运行目录。
- `api_http_status:400`：模型名或请求格式不被接口接受，检查 `DEEPSEEK_MODEL` 和 `DEEPSEEK_BASE_URL`。
- `curl_error` 且包含 `127.0.0.1:7890`：代理端口不可用，关闭代理配置或启动正确代理。
- `curl_error` 且包含 `SSL certificate`：CA 证书路径或证书链异常，按第 8.1 和第 8.2 节处理。
- `Could not resolve host` 或 `timed out`：DNS、网络或代理问题，先直连测试，必要时再启用可用代理。


## 9. 页面和接口依赖

| 页面 | 前端入口 | 主要接口 | 主要数据 |
| --- | --- | --- | --- |
| 原版正向 | `flyeval_new/index.html` | `php/CalcReqData.php` | 原表 `motor`、`propeller`、`esc`、`battery`。 |
| 评估 | `flyeval_new/eval.html` | `php/EnduranceEval.php` | `remodel_uavprop10k_test`、`data/UAVProp-10K.imputed_backup_clean.csv`、内置四类电池模型。 |
| 设计 | `flyeval_new/design.html` | `php/ReCalcReq_v2.php` | `selection_v2_engine.php` 查询 `remodel_uavprop10k_test`。 |
| AI 解析 | 设计页悬浮助手 | `php/SelectionV2AiParse.php` | `.env` 中的模型配置；无 Key 时本地解析。 |
| 反馈日志 | 设计页反馈功能 | `php/SelectionV2Feedback.php` | 写入 `flyeval_new/logreport/selection_v2_feedback.log`。 |

评估页中的四类电池模型当前写在 `EnduranceEval.php` 内：

| 类型 | 标称单芯电压 | 计算单芯电压 | 截止单芯电压 | 能量密度 |
| --- | --- | --- | --- | --- |
| 普通 LiPo | 3.7 V | 3.85 V | 3.5 V | 约 182 Wh/kg |
| LiHV | 3.95 V | 4.05 V | 3.0 V | 约 280 Wh/kg |
| 三元锂 | 3.6 V | 3.6 V | 2.5 V | 约 230 Wh/kg |
| LFP | 3.3 V | 3.25 V | 2.0 V | 约 113 Wh/kg |

这些值用于电池重量估算、负载电压估算、续航时间和控制模型中的相关补充计算。

算法说明文档：

| 文档 | 适用页面 | 说明 |
| --- | --- | --- |
| [评估页面输出参数与算法说明](flyeval_eval_algorithm_zh.md) | `eval.html` | 逐项说明基本信息、悬停性能、最大油门性能、整体性能、控制模型中每个输出参数的来源、公式和估算可靠性。 |
| [设计页面逆向选型算法说明](flyeval_design_algorithm_zh.md) | `design.html` | 说明逆向选型输入、候选库筛选、性能估算、偏好权重、评分排序、多样性控制和推荐输出字段。 |

## 10. 页面使用说明

### 10.1 原版正向

访问：

```text
http://127.0.0.1/rflysim.com/flyeval_new/index.html
```
![原版正向](assets/selection_v2/flyeval.png)

该页面保留官网原版正向逻辑。用户选择或输入机型、重量、轴距、气动外形、飞行环境、电机、螺旋桨、电调、电池等参数后，页面调用 `php/CalcReqData.php` 输出正向性能结果和控制模型结果。

该页面不要改成新逆向算法。当前新算法集中在 `eval.html`。

### 10.2 评估

访问：

```text
http://127.0.0.1/rflysim.com/flyeval_new/eval.html
```
![评估页面](assets/selection_v2/evaluate.png)

当前输入包含：

- 旋翼结构、重量类型、重量、预计重量。
- 机架轴距、气动外形、飞行海拔、空气温度、飞控和附件电流。
- 电机品牌、电机型号、螺旋桨型号、电池串数、推荐电调。
- 电池类型、电池容量、电池重量。

页面会在必要信息输入完成后预估合理重量范围。用户输入重量超出范围时，页面会用红色提示。计算结果包括：

- 基本信息。
- 详细信息：悬停性能、最大油门性能、整体性能。
- 控制模型。
- 新闻与文档。

算法口径：

- 基础动力组合来自 `remodel_uavprop10k_test`。
- 测试曲线优先来自 `UAVProp-10K.imputed_backup_clean.csv`。
- CSV 缺失的转速、扭矩、油门点等参数使用补充估算模型。
- 机体惯量、气动、Jm、Tm 等控制模型参数按当前补充算法估算到接近原正向页面口径。
- 每个输出参数的具体公式和估算可靠性见 [评估页面输出参数与算法说明](flyeval_eval_algorithm_zh.md)。

### 10.3 设计

访问：

```text
http://127.0.0.1/rflysim.com/flyeval_new/design.html
```
![设计页面](assets/selection_v2/design.png)

该页面是当前正式的新逆向设计页。用户输入载重、续航、速度、机型、海拔、设计偏好等需求后，页面调用 `php/ReCalcReq_v2.php`，由 `selection_v2_engine.php` 在 `remodel_uavprop10k_test` 中搜索并评分，输出推荐动力系统组合。

推荐结果包含电机型号、电调型号、桨型号、电池规格建议、机架轴距、悬停时间、可用负载、飞行速度和整机重量。具体候选筛选、偏好权重、评分排序和输出字段说明见 [设计页面逆向选型算法说明](flyeval_design_algorithm_zh.md)。

AI 选型助手已集成在该页面内。用户可以用自然语言描述需求，接口会解析为结构化选型参数。没有 API Key 时仍可用本地规则解析，但推荐质量会下降。
![AI选型助手](assets/selection_v2/AI_select.png)

旧的 `design_ai_beta.html` 不再作为正式文件上传。当前部署验收时，如果导航栏出现“设计 AI Beta”，说明部署了旧文件。

## 11. 本地验证清单

### 11.1 PHP 语法检查

```powershell
$php = "C:\wamp\bin\php\php5.5.12\php.exe"
$siteRoot = "C:\wamp\www\rflysim.com\flyeval_new"

& $php -l "$siteRoot\php\CalcReqData.php"
& $php -l "$siteRoot\php\EnduranceEval.php"
& $php -l "$siteRoot\php\ReCalcReq_v2.php"
& $php -l "$siteRoot\php\SelectionV2AiParse.php"
& $php -l "$siteRoot\php\SelectionV2Feedback.php"
```

每条命令应输出 `No syntax errors detected`。

![AI接口测试](assets/selection_v2/AI-test.png)

### 11.2 JS 语法检查

如果本机安装了 Node，可执行：

```powershell
$node = "C:\nodejs\node.exe"
$siteRoot = "C:\wamp\www\rflysim.com\flyeval_new"

& $node --check "$siteRoot\js\endurance-eval.js"
& $node --check "$siteRoot\js\uav-assistant-widget.js"
```

如果没有 Node，本项可跳过，改为通过浏览器控制台检查是否报错。

### 11.3 HTTP 访问检查

确认 WAMP 为绿色后执行：

```powershell
Invoke-WebRequest "http://127.0.0.1/rflysim.com/flyeval_new/index.html" -UseBasicParsing
Invoke-WebRequest "http://127.0.0.1/rflysim.com/flyeval_new/eval.html" -UseBasicParsing
Invoke-WebRequest "http://127.0.0.1/rflysim.com/flyeval_new/design.html" -UseBasicParsing
```
![AI状态码](assets/selection_v2/AI-status-code.png)
状态码应为 `200`。

检查评估元数据接口：

```powershell
Invoke-RestMethod "http://127.0.0.1/rflysim.com/flyeval_new/php/EnduranceEval.php?action=meta"
```

预期返回 JSON，且 `success` 为 `true`，`brands`、`voltages` 不为空。

检查 AI 解析接口：

```powershell
$body = @{
  message = "四旋翼，载重 1kg，续航 30 分钟，优先续航"
  current_requirements = @{}
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1/rflysim.com/flyeval_new/php/SelectionV2AiParse.php" `
  -ContentType "application/json" `
  -Body $body
```

预期返回 `success: true`。如果没有配置 API Key，返回结果的来源可能是本地解析。


![AI调用成功](assets/selection_v2/AI_success.png)

`php/ReCalcReq_v2.php` 需要 AJAX Header，直接在浏览器打开会显示 `Access Denied!`，这是正常行为。设计页能正常计算即可。

## 12. 常见问题

### 12.1 浏览器打开后仍是旧页面

原因通常是访问了旧入口或没有同步到 WAMP。应访问：

```text
http://127.0.0.1/rflysim.com/flyeval_new/index.html
http://127.0.0.1/rflysim.com/flyeval_new/eval.html
http://127.0.0.1/rflysim.com/flyeval_new/design.html
```

不要用旧入口 `index_v2.html`、`recalc.html?algo=v2` 验收当前新站点。

### 12.2 导航栏又出现“设计 AI Beta”

说明部署源不是最新版本，或从旧仓库覆盖了 WAMP 运行目录。使用第 5 节的源码一致性检查定位文件，修复后再同步部署。

正式版本只保留“设计”，因为 `design.html` 已经集成 AI 选型助手。

### 12.3 评估页下拉框为空

优先检查：

```powershell
& "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe" -u root -N -e "USE bdm258386620_db; SELECT COUNT(*) FROM remodel_uavprop10k_test;"
```

如果结果为 `0` 或报表不存在，需要重新导入 `remodel_uavprop10k_test.sql`。

### 12.4 原版正向页面组件库为空

检查原官网基础表：

```powershell
& "C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe" -u root -N -e "USE bdm258386620_db; SELECT COUNT(*) FROM motor; SELECT COUNT(*) FROM propeller; SELECT COUNT(*) FROM esc; SELECT COUNT(*) FROM battery;"
```

如果表缺失或数量为 `0`，需要重新导入 `bdm258386620_db.sql`。

### 12.5 AI 助手无法联网

检查 `.env`：

- `DEEPSEEK_API_KEY` 是否填写。
- `DEEPSEEK_BASE_URL` 是否正确。
- `AI_CA_BUNDLE` 是否指向本机存在的 CA 文件。
- 公司网络是否需要 `HTTP_PROXY`、`HTTPS_PROXY`。

即使联网失败，接口也会退回本地解析；如果页面完全无响应，再看浏览器控制台和 PHP 错误日志。

### 12.6 反馈和日志没有文件

检查目录：

```powershell
Test-Path "C:\wamp\www\rflysim.com\flyeval_new\logreport"
```

如果为 `False`：

```powershell
New-Item -ItemType Directory -Force "C:\wamp\www\rflysim.com\flyeval_new\logreport"
```

日志文件包括：

```text
flyeval_new\logreport\selection_v2.log
flyeval_new\logreport\selection_v2_feedback.log
```

### 12.7 PHP 报 `mysql_connect` 不存在

说明使用了 PHP 7/8。当前代码需要 PHP 5.5.12，建议回到仓库自带 WAMP 2.5 环境。

## 13. 维护规则

- 当前正式开发和验收以 `flyeval_new` 为准。
- 原版正向页面 `index.html` 保持原官网算法，不把新逆向估算算法塞回原正向页。
- 新评估算法集中维护在 `php/EnduranceEval.php` 和 `js/endurance-eval.js`；输出参数说明同步维护在 [评估页面输出参数与算法说明](flyeval_eval_algorithm_zh.md)。
- 新逆向设计算法集中维护在 `php/selection_v2_engine.php`、`php/ReCalcReq_v2.php` 和 `js\uav-assistant-widget.js`；选型算法说明同步维护在 [设计页面逆向选型算法说明](flyeval_design_algorithm_zh.md)。
- 修改运行目录中的代码后，必须回写到仓库；否则下一次从仓库部署会覆盖掉运行目录修复。
- 修改仓库代码后，必须同步到 WAMP；否则浏览器仍会访问旧文件。
- `.env`、日志和本机临时备份不提交、不覆盖他人环境。

完成部署后，至少用浏览器手动验证三件事：

1. 原版正向页面能打开并计算。
2. 评估页面能加载品牌、型号、螺旋桨、电池串数，并输出基本信息、详细信息和控制模型。
3. 设计页只显示“设计”入口，AI 选型助手能打开，至少能完成本地规则解析或在线模型解析。
