# FlyEval 最终包文档索引

本目录存放当前最终版网站相关文档副本。部署和交接优先阅读：

1. `flyeval_v2_full_site_user_guide_zh.md`
2. `flyeval_eval_algorithm_zh.md`
3. `flyeval_design_algorithm_zh.md`

这是当前 `flyeval_new` 正式网站的主部署文档，已同步到最终版数据库包路径：

```text
C:\zzy_test\rflysim.com\数据库备份\FlyEval_Final_Database_20260706
```

其他 `selection_*` 文档主要用于追溯新逆向设计、AI 选型助手、动态权重和验收过程。其中 `flyeval_selection_v2_user_guide_zh.md`、`selection_v2_acceptance_report_zh.md` 也已同步到最终版数据库包路径。

当前正式页面算法说明：

- `flyeval_eval_algorithm_zh.md`：说明 `eval.html` 评估页每个输出参数的来源、公式、估算方法和可靠性。
- `flyeval_design_algorithm_zh.md`：说明 `design.html` 逆向设计页的输入接口、候选筛选、评分排序、AI 助手关系和输出字段。

当前最终网站不默认依赖：

- `forward_v2_derived_from_remodel.sql`
- `motor_v2_merged`
- `propeller_v2_merged`
- `esc_v2_merged`
- `battery_v2_merged`

当前最终网站实际依赖：

- MySQL 数据库：`bdm258386620_db`
- 原版正向表：`motor`、`propeller`、`esc`、`battery`
- 新逆向/评估表：`remodel_uavprop10k_test`
- 评估页 CSV：`data\UAVProp-10K.imputed_backup_clean.csv`
- 评估页电池模型归档：`data\flyeval_battery_model_profiles.csv`
- 新逆向设计配置：`config\selection_profiles.json`、`config\selection_v2_defaults.json`
