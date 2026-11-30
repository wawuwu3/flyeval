# FlyEval 无人机选型与性能评估

网站入口为 [index.html](index.html)，新版选型页面位于 [flyeval_new](flyeval_new/)。本地部署步骤见[部署与更新指南](md/flyeval_deployment_update_guide.md)。数据库目录包含建表、迁移、导入脚本和部件价格快照。全库恢复可使用 [FlyEvalDatabase 的发布清单](http://rflysim.synology.me:8418/RflyDev/FlyEvalDatabase/src/branch/main/releases/20261130/manifest.json)。

数据库连接可通过本地配置或 RFLYSIM_DB_HOST、RFLYSIM_DB_USER、RFLYSIM_DB_PASSWORD 和 RFLYSIM_DB_NAME 设置。邮件功能从 RFLYSIM_SMTP_HOST、RFLYSIM_SMTP_PORT、RFLYSIM_SMTP_USER、RFLYSIM_SMTP_PASSWORD、RFLYSIM_SMTP_FROM 和 RFLYSIM_SMTP_TO 读取配置。AI 服务配置模板见 [.env.example](.env.example)。

两个大安装包通过 Git LFS 下载。安装 Git LFS 后运行 git lfs pull。

## 部件价格数据库

[2026 年 11 月 30 日 SQL 快照](数据库文件/备份/20261130/flyeval_component_prices.sql) 包含电机、电调、螺旋桨和电池的目录及关联价格，共 8 张表。快照已在临时 MySQL 库恢复验证，8 张表的行数与校验值均与导出库一致。

### 恢复

在独立的 MySQL 数据库中导入已有的 FlyEval 基础备份，再向同一个库导入本快照。导入会重建这 8 张表。校验完成后，将 FlyEval 的数据库连接切换到恢复后的库。
