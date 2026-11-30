# FlyEval 最终版数据库包

本目录是当前 `flyeval_new` 正式网站使用的数据归档包，路径为：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706
```

## 包内文件

| 路径 | 用途 |
| --- | --- |
| `sql\bdm258386620_db.sql` | 原版正向页面必需，提供 `motor`、`propeller`、`esc`、`battery` 等原官网正向表。 |
| `sql\remodel_uavprop10k_test.sql` | 评估页和新逆向设计页必需，提供 `remodel_uavprop10k_test` 动力系统组合表。 |
| `data\UAVProp-10K.imputed_backup_clean.csv` | 评估页直接读取的补齐厂商测试曲线 CSV，不导入 MySQL。 |
| `data\flyeval_battery_model_profiles.csv` | 从 `EnduranceEval.php` 当前四类电池模型导出的归档 CSV，便于算法和文档追溯。 |
| `config\selection_profiles.json` | 新逆向设计页评分 profile 配置。 |
| `config\selection_v2_defaults.json` | 新逆向设计页默认权重和约束配置。 |
| `docs\` | 与当前最终网站部署、算法、验收相关的文档副本。 |
| `import_final_database.ps1` | 最终版数据库导入与数据文件恢复脚本。 |

## 不包含的历史数据

`forward_v2_derived_from_remodel.sql` 中的 `*_v2_merged` 表不是当前最终网站默认依赖，只用于历史正向 V2 验证入口，因此没有放入最终必需包。

`remodel_uavprop10k_stage.sql` 是数据整理中间表，当前页面不直接查询，也没有放入最终必需包。

## 最小恢复口径

1. 将仓库部署到 WAMP：`C:\wamp\www\rflysim.com`。
2. 执行本目录下的 `import_final_database.ps1`。
3. 确认 MySQL 中存在 `bdm258386620_db`，并且以下表行数大于 0：
   - `motor`
   - `propeller`
   - `esc`
   - `battery`
   - `remodel_uavprop10k_test`
4. 确认运行目录存在：
   - `C:\wamp\www\rflysim.com\flyeval_new\data\UAVProp-10K.imputed_backup_clean.csv`
   - `C:\wamp\www\rflysim.com\flyeval_new\php\config\selection_profiles.json`
   - `C:\wamp\www\rflysim.com\flyeval_new\php\config\selection_v2_defaults.json`

