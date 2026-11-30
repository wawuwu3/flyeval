---
name: sync-endurance-curves-to-db
description: 将本地 UAVProp 续航曲线 CSV 校验、映射并安全同步到本地 staging 或远程 MySQL 的三张曲线表，同时验证数据完整性和 PHP 的 uavprop_db 数据源。用于 UAVProp CSV 更新、曲线表重建、服务器数据库同步、曲线映射排错、数据库曲线生成验收，或用户提到“CSV 导入 DB”“更新远程曲线表”“验证 source=uavprop_db”时。
---

# 同步续航曲线到数据库

使用仓库现有导入器完成 `CSV -> 扫描组 -> 组合映射 -> MySQL -> PHP` 全链路维护。始终先 dry-run 和本地验证，远程写入前必须确认备份并获得用户明确授权。

## 固定资源

- CSV：`data/UAVProp-10K.imputed_backup_clean.csv`
- 导入器：`tools/import_endurance_curves_to_db.py`
- 建表 SQL：`数据库文件/建表/create_uavprop_curve_tables.sql`
- 组合来源表：`remodel_uavprop10k_test`，导入器只读该表
- 目标表：`uavprop_curve_scan`、`uavprop_curve_point`、`uavprop_curve_lookup`
- 运行时入口：`php/EnduranceEval.php`

不要复制或另写一套 CSV 解析、型号归一化或映射脚本。变更规则时修改现有导入器，并同步更新本 Skill。

## 数据口径

- 主键格式：`MotorBrand|MotorModel|PropModel|VoltageS`，例如 `SunnySky|V4006 KV380|EOLO CN13X5|4S`。
- `scan` 保存 CSV 中按“电机 + 螺旋桨 + 电压扫描组”划分的原始扫描。
- `point` 保存每个扫描的原始曲线点。
- `lookup` 把网页可选组合映射到最合适的扫描，主键就是 `curve_key`。
- 匹配先归一化型号和螺旋桨名称，再要求单节电压位于 `3.3V~4.5V`。
- 候选扫描优先保留至少 3 个有效点，再选择最接近 `S 数 * 3.7V` 的扫描；电压差相同则选择有效点更多者。
- 未映射组合会在 PHP 中退回 `formula`，不能把 `unmapped=0` 当作强制条件。

区分三类点数：DB 中 `point_count` 是原始点数；接口 `measured_points` 是实测范围内按 5% 油门插值得到的显示点；接口 `points` 和 `fitted_points` 固定为 0%~100% 的 21 个点。三者通常不相等。

## 安全边界

- 不输出、记录或提交数据库密码，不把密码写入 Skill、命令脚本或 Git。
- 不上传或覆盖服务器的 `php/mysql.class.php` 和本地 `php/config/database.local.php`。
- 不修改 `remodel_uavprop10k_test`。记录同步前后行数，必须保持不变。
- 不在未备份时对远程使用 `--apply`。
- 远程 `--apply` 前展示 dry-run 摘要、目标主机和数据库名，并等待用户明确确认。
- `--apply` 会在一个事务内清空并重建三张曲线表的数据。只允许操作明确指定的目标库。
- 仅当服务器账号仍使用旧密码哈希时添加 `--legacy-auth`；它会向 MySQL 客户端传递 `--secure-auth=OFF`。
- 三张曲线表全部存在时，PHP 不再用 CSV 补单条缺失映射；缺失映射直接回退公式，因此必须检查映射覆盖率。

## 1. 检查输入

在仓库根目录执行：

```powershell
$csv = 'data\UAVProp-10K.imputed_backup_clean.csv'
Get-Item -LiteralPath $csv | Select-Object FullName,Length,LastWriteTime
Get-FileHash -Algorithm SHA256 -LiteralPath $csv
(Import-Csv -LiteralPath $csv).Count
python tools\import_endurance_curves_to_db.py --help
```

确认 CSV 包含导入器声明的 `REQUIRED_COLUMNS`，并确认 MySQL 客户端路径。WAMP 当前常用路径：

```powershell
$mysql = 'C:\wamp\bin\mysql\mysql5.6.17\bin\mysql.exe'
Test-Path -LiteralPath $mysql
```

当前基线仅用于识别异常，不是未来更新的硬编码目标：

```text
CSV SHA256: BB4EBBB3747C9A93525A5271BCBD021A0C7606D500CA1F55F9B432AB28DD9B34
rows=11093
scans=952
db_combinations=2277
mapped=959
unmapped=1318
```

CSV 有意更新后，记录新的哈希和计数，不要求继续等于该基线。

## 2. 本地 dry-run

优先使用包含远程 `remodel_uavprop10k_test` 最新快照的本地 staging 库：

```powershell
python tools\import_endurance_curves_to_db.py `
  --mysql-bin $mysql `
  --host 127.0.0.1 `
  --port 3306 `
  --user root `
  --database rflysim_server_stage
```

检查输出中的 `rows`、`scans`、`db_combinations`、`mapped` 和 `unmapped`。抽查前 10 条 `unmapped`，确认是确实没有 CSV 曲线，而不是品牌拆分、型号拼写或螺旋桨规范化回归。

## 3. 本地写入和校验

确认目标确为 staging 库后执行：

```powershell
python tools\import_endurance_curves_to_db.py `
  --mysql-bin $mysql `
  --host 127.0.0.1 `
  --port 3306 `
  --user root `
  --database rflysim_server_stage `
  --apply
```

执行“完整性 SQL”一节。必须满足：

- 三张表计数与导入摘要一致。
- `scan_point_count_mismatches=0`。
- `orphan_points=0`。
- `orphan_lookups=0`。
- `lookup_without_remodel=0`。
- `remodel_uavprop10k_test` 行数未变化。

## 4. 远程 dry-run 和写入

从部署密钥或交互输入向当前 PowerShell 会话注入密码，禁止把真实密码写进命令、文档或文件：

```powershell
$securePassword = Read-Host 'Remote DB password' -AsSecureString
$credential = New-Object System.Management.Automation.PSCredential('unused', $securePassword)
$env:RFLYSIM_DB_PASSWORD = $credential.GetNetworkCredential().Password
```

先执行远程 dry-run。主机、用户和库名使用实际部署配置，不要在报告中输出密码：

```powershell
python tools\import_endurance_curves_to_db.py `
  --mysql-bin $mysql `
  --host '<REMOTE_HOST>' `
  --port 3306 `
  --user '<REMOTE_USER>' `
  --password-env RFLYSIM_DB_PASSWORD `
  --database '<REMOTE_DB>' `
  --legacy-auth
```

对照本地 dry-run；远程 `db_combinations` 应与目标服务器当前组合表一致。然后确认以下条件：

1. 用户已备份远程三张曲线表，或明确接受首次创建。
2. 已记录远程 `remodel_uavprop10k_test` 行数。
3. 目标主机、数据库名和账号正确。
4. 用户已明确批准本次远程写入。

仅在全部满足后，在同一命令末尾添加 `--apply`。完成后立即运行完整性 SQL 和样例 SQL。最后清除会话密码：

```powershell
Remove-Item Env:RFLYSIM_DB_PASSWORD -ErrorAction SilentlyContinue
$credential = $null
$securePassword = $null
```

若远程账号已改为新版密码哈希，移除 `--legacy-auth`。

## 完整性 SQL

在目标库执行以下 MySQL 5.1 兼容查询：

```sql
SELECT 'remodel_rows' AS metric, COUNT(*) AS value
FROM remodel_uavprop10k_test
UNION ALL
SELECT 'curve_scans', COUNT(*) FROM uavprop_curve_scan
UNION ALL
SELECT 'curve_points', COUNT(*) FROM uavprop_curve_point
UNION ALL
SELECT 'curve_mappings', COUNT(*) FROM uavprop_curve_lookup;

SELECT COUNT(*) AS scan_point_count_mismatches
FROM uavprop_curve_scan s
LEFT JOIN (
    SELECT scan_id, COUNT(*) AS stored_points
    FROM uavprop_curve_point
    GROUP BY scan_id
) p ON p.scan_id = s.scan_id
WHERE s.point_count <> IFNULL(p.stored_points, 0);

SELECT COUNT(*) AS orphan_points
FROM uavprop_curve_point p
LEFT JOIN uavprop_curve_scan s ON s.scan_id = p.scan_id
WHERE s.scan_id IS NULL;

SELECT COUNT(*) AS orphan_lookups
FROM uavprop_curve_lookup l
LEFT JOIN uavprop_curve_scan s ON s.scan_id = l.scan_id
WHERE s.scan_id IS NULL;

SELECT COUNT(*) AS lookup_without_remodel
FROM uavprop_curve_lookup l
LEFT JOIN remodel_uavprop10k_test r
  ON r.MotorBrand = l.motor_brand
 AND r.MotorModel = l.motor_model
 AND r.PropModel = l.prop_model
 AND ABS(r.VoltageV - l.voltage_s) < 0.000001
WHERE r.MotorBrand IS NULL;
```

## 样例 SQL

使用已知组合验证映射、点数和运行时有效字段：

```sql
SELECT
    l.curve_key,
    l.scan_id,
    s.reference_voltage_v,
    s.point_count AS declared_points,
    COUNT(p.point_no) AS stored_points,
    SUM(CASE
        WHEN p.thrust_g > 0
         AND (p.rpm_normalized > 0 OR p.rpm_display > 0)
        THEN 1 ELSE 0
    END) AS php_usable_points,
    ROUND(MIN(p.throttle_completed) * 100, 2) AS min_throttle_pct,
    ROUND(MAX(p.throttle_completed) * 100, 2) AS max_throttle_pct,
    MIN(p.thrust_g) AS min_thrust_g,
    MAX(p.thrust_g) AS max_thrust_g
FROM uavprop_curve_lookup l
JOIN uavprop_curve_scan s ON s.scan_id = l.scan_id
JOIN uavprop_curve_point p ON p.scan_id = l.scan_id
WHERE l.curve_key = 'SunnySky|V4006 KV380|EOLO CN13X5|4S'
GROUP BY l.curve_key, l.scan_id, s.reference_voltage_v, s.point_count;
```

当前样例预期为 `scan_id=448`、参考电压 `14.8V`、声明点数和存储点数均为 6、有效油门约 `35.93%~84.67%`、拉力 `200g~710g`。CSV 更新后 `scan_id` 可能改变，不要把它作为永久断言；应继续断言键存在、点数一致且有效点不少于 2。

## PHP 验收

部署当前 `php/EnduranceEval.php` 后，通过页面选择一个已映射组合并在浏览器开发者工具的 Network 中检查 `action=thrust_curve` 响应：

- `success=true`。
- `curve.source="uavprop_db"`。
- `curve.points` 和 `curve.fitted_points` 各有 21 点。
- `curve.measured_points` 非空；它的数量不要求等于 DB 原始点数。

数据源判定：

- `uavprop_db`：三张表命中，验收通过。
- `uavprop_csv`：三张曲线表未完整部署，仍在迁移回退路径。
- `formula`：当前组合没有 DB 映射或曲线点不可用，检查 `curve_key`、电压范围和有效字段。

需要证明服务器不依赖 CSV 时，不上传 CSV，并确认已部署的三张表和 PHP 版本匹配。不要在生产服务器上临时改名或删除已有文件来做验证。

## 失败和回滚

- dry-run 失败：停止，不执行 `--apply`；先修复 CSV 列、MySQL 连接或 `remodel` 快照。
- 完整性指标非零：停止 PHP 部署，保存查询结果并恢复三张曲线表备份。
- `remodel` 行数变化：立即停止；导入器不应写该表，调查是否误连数据库或存在并发操作。
- 远程认证报旧密码错误：仅对确认使用旧哈希的 MySQL 5.1 账号添加 `--legacy-auth`，不要降低其他环境的认证设置。
- 回滚只恢复 `uavprop_curve_scan`、`uavprop_curve_point`、`uavprop_curve_lookup`，不得覆盖用户已更新的 `remodel_uavprop10k_test`。

## 完成报告

报告 CSV 路径、SHA256、数据行数、目标环境、dry-run 摘要、导入前三张表计数、导入后三张表计数、四项完整性结果、样例键结果和接口 `source`。不得包含密码或完整数据库连接字符串。
