# FlyEval 维护文档索引

本目录统一存放开发过程中生成的 FlyEval 维护、部署、数据和调研文档。文档移动后应同步更新仓库内引用，新增同类文档也应直接放在本目录。

## 部署与发布

- [FlyEval 部署与更新指南](flyeval_deployment_update_guide.md)：本地测试、全量上云、验证和回滚流程。
- [服务器部署文件清单（2026-07-22）](flyeval_server_deployment_files_20260722.md)：根据当时 Git 更新整理的服务器复制范围和注意事项。

## 数据维护

- [静态下拉目录生成与使用指南](flyeval_static_catalog_guide.md)：生成和维护首页静态品牌、型号、螺旋桨及拉力范围目录。
- 数据库曲线同步流程由 [sync-endurance-curves-to-db Skill](../.claude/skills/sync-endurance-curves-to-db/SKILL.md) 维护。

## 算法与选型

- [逆向设计多电池类型与 V2 核心参数化方案](inverse_design_battery_profile_v2_plan.md)：共享电池模型、逆向求解公式、页面与 AI 联动、测试、部署风险和回滚方案。
- [逆向设计气动外形与共享阻力模型实施记录](inverse_design_aerodynamic_model_plan.md)：正反向气动口径、速度公式、页面与 AI 联动、兼容策略及本地验收结果。
- [正向评估与逆向设计悬浮提示统一方案](forward_reverse_tooltip_unification_plan.md)：记录逆向页已实施提示、首页 18 个字段建议文案、共享样式与交互规范及验收步骤。
- [Selection V2 正逆向续航与悬停曲线一致性修复](selection_v2_forward_reverse_curve_consistency_fix.md)：记录续航跳转偏差、曲线悬停点偏差的根因、统一公式、实测电流批量预取、部署要求和验收结果。

## 调研资料

- [多旋翼电机与螺旋桨市场概览（2025-2026）](motor_propeller_market_overview_2026_zh.md)。

## 目录边界

- `.claude/skills/`：可执行工作流和配套脚本说明，保留标准 `SKILL.md` 结构。
- `md/`：AI 生成或整理的维护、部署、分析和调研 Markdown。
- `docs/`：网站 Docsify 页面及其导航、资源；不批量迁移，避免破坏网站链接。
- `数据库文件/`：历史备份、数据库迁移、建表及批量导入 SQL；备份内部保留原归档结构。
