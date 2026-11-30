# Selection V2 数据库日志维护说明

## 功能说明

Selection V2 选型运行日志已从持续追加的 `logreport/selection_v2.log` 迁移到 MySQL。
数据库写入失败时会直接跳过日志，不会中断选型请求，也不会回退到文件追加。

使用以下两张表：

- `selection_v2_run_log`：最近的逐次选型明细。
- `selection_v2_daily_stats`：按日期、状态、偏好配置和偏好来源汇总的统计数据。

隐私处理：

- 不保存原始 IP 地址。
- 不保存原始 User-Agent。
- 两者只保存使用 HMAC-SHA256 生成的 64 位哈希。
- 可通过服务器环境变量 `RFLYSIM_LOG_HASH_SALT` 覆盖代码中的部署盐值。

## 容量限制

- 明细最多保留 10,000 条。
- 明细最多保留 30 天，两个条件任一超限都会清理。
- 日汇总最多保留 730 天。
- 每次成功写入日志后自动执行清理，不依赖 MySQL Event Scheduler 或系统定时任务。

## 相关文件

```text
php/selection_v2_engine.php
php/selection_v2_db_log.php
flyeval_new/php/selection_v2_engine.php
flyeval_new/php/selection_v2_db_log.php
数据库文件/建表/create_selection_v2_log_tables.sql
tools/apply_selection_v2_log_schema.php
tools/import_selection_v2_log.php
```

`flyeval_new/php/selection_v2_db_log.php` 复用主目录的日志实现，避免两份保留规则出现差异。

## 本地建表

在仓库根目录执行：

```powershell
C:\wamp\bin\php\php5.5.12\php.exe tools\apply_selection_v2_log_schema.php C:\wamp\www\rflysim.com\php\config\database.local.php
```

仅检查连接、数据库版本、表是否存在和当前行数：

```powershell
C:\wamp\bin\php\php5.5.12\php.exe tools\apply_selection_v2_log_schema.php C:\wamp\www\rflysim.com\php\config\database.local.php --check-only
```

## 远程建表

先在当前命令行进程中设置数据库环境变量，再执行建表工具。不要把账号密码写入命令记录或文档。

```powershell
$env:RFLYSIM_DB_HOST = "远程数据库地址"
$env:RFLYSIM_DB_USER = "数据库账号"
$env:RFLYSIM_DB_PASSWORD = "数据库密码"
$env:RFLYSIM_DB_NAME = "数据库名"
C:\wamp\bin\php\php5.5.12\php.exe tools\apply_selection_v2_log_schema.php --env
C:\wamp\bin\php\php5.5.12\php.exe tools\apply_selection_v2_log_schema.php --env --check-only
```

执行后应立即清除当前进程中的环境变量。

## 导入旧日志

先预检，不写数据库：

```powershell
C:\wamp\bin\php\php5.5.12\php.exe tools\import_selection_v2_log.php C:\wamp\www\rflysim.com\php\config\database.local.php G:\rflysim.com\logreport\selection_v2.log --dry-run
```

确认统计后执行导入：

```powershell
C:\wamp\bin\php\php5.5.12\php.exe tools\import_selection_v2_log.php C:\wamp\www\rflysim.com\php\config\database.local.php G:\rflysim.com\logreport\selection_v2.log
```

导入规则：

- 最多读取日志末尾 10,000 条。
- 超过 30 天的记录直接跳过。
- 使用事件哈希去重，重复运行不会重复导入明细和日汇总。
- 导入过程使用事务，任一数据库写入失败会整体回滚。

## 上线文件

服务器至少需要同步：

```text
php/selection_v2_engine.php
php/selection_v2_db_log.php
```

同步 PHP 前，必须先在服务器数据库执行建表 SQL。数据库未建表时选型仍可运行，但不会记录日志。

## 验证 SQL

查看最近明细：

```sql
SELECT id, created_at, status, profile, preference_source,
       selected_count, duration_ms, LENGTH(ip_hash) AS ip_hash_len
FROM selection_v2_run_log
ORDER BY id DESC
LIMIT 10;
```

查看日汇总：

```sql
SELECT stat_date, status, profile, preference_source,
       request_count,
       ROUND(duration_total_ms / request_count, 2) AS average_duration_ms,
       duration_max_ms,
       selected_count_total
FROM selection_v2_daily_stats
ORDER BY stat_date DESC, request_count DESC;
```

检查容量和时间边界：

```sql
SELECT COUNT(*) AS detail_rows,
       MIN(created_at) AS oldest_detail,
       MAX(created_at) AS newest_detail
FROM selection_v2_run_log;

SELECT COUNT(*) AS daily_rows,
       MIN(stat_date) AS oldest_day,
       MAX(stat_date) AS newest_day
FROM selection_v2_daily_stats;
```
