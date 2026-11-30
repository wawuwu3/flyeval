# 数据库备份目录索引

当前 FlyEval 最终版网站的数据包以此目录为准：

```text
rflysim.com\数据库文件\备份\FlyEval_Final_Database_20260706
```

部署新环境时优先使用该目录下的：

- `README_最终版数据库包.md`
- `import_final_database.ps1`
- `docs\flyeval_v2_full_site_user_guide_zh.md`

开发上下文（**非数据库**，但按本目录归档）：

| 路径 | 说明 |
| --- | --- |
| `FlyEval_Dev_Context_20260717\README_开发上下文与决策记录.md` | 2026-07-17 归档。记录**为什么这么设计**、踩过的坑与根因、**否定过的方案**、已知隐患清单、环境备忘。交接必读，与 `md\flyeval_deployment_update_guide.md`（怎么部署）互补。 |

历史目录说明：

| 路径 | 说明 |
| --- | --- |
| `20260529\bdm258386620_db.sql` | 原官网基础库来源，已复制进最终包 `sql\bdm258386620_db.sql`。 |
| `20260611\remodel_uavprop10k_test.sql` | 新逆向/评估组合表来源，已复制进最终包 `sql\remodel_uavprop10k_test.sql`。 |
| `20260611\remodel_uavprop10k_stage.sql` | 数据整理中间表，当前最终网站不直接查询。 |
| `20260611\forward_v2_derived_from_remodel.sql` | 历史正向 V2 派生表，当前最终网站不默认依赖。 |
| `wamp_2.5_XiaZaiBa.zip` | WAMPServer 2.5 安装包。 |
