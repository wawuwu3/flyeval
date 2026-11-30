# 50 项跨领域无人机设计任务对比

`cases.csv` 包含 10 个应用领域、每类 5 条合成设计简报。每条都明确给出多旋翼构型、包含电池和任务设备的整机重量、目标悬停时间、起飞海拔、电池化学体系及用途。它们是待验证的设计任务，不是已经制造或飞行的 50 架无人机；任务参数尚未经领域专家审核。

## 比较对象

1. **完整链路：** 相同任务文本先交给项目现有的大语言模型需求解析器，再将解析参数交给 Selection V2，取首选配置。该自动化实验没有真人点击确认，解析字段准确率单独统计。
2. **仅大模型：** 使用项目 `php/config/ai.php` 配置的同一模型，直接根据相同任务文本生成一套电机、桨、电调、电池和机架配置。此路不调用零件库、检索或选型器。原始回答完整保存。
3. **已确认参数 + FlyEval：** 将任务表中明确给出的参数直接输入 Selection V2，作为选型器在解析无误时的诊断上界；不是主要的端到端对照组。

两组的首选配置都尽可能交给同一个 `EnduranceEval.php` 正向评估器。仅大模型方案必须先精确匹配本地零件库的电机品牌、型号、桨型号和电池串数；不自动用相似部件替代。只有匹配成功且给出容量与机架尺寸时才进行同模型性能复算。

“严格预测通过”定义为正向评估成功、预测悬停时间达到输入目标且没有安全警告。它仍是**模型预测**，不代表零件机械兼容、可购买、台架合格或飞行达标。大模型自报的预测续航不用于通过判定。价格不纳入两组共同评分，因为纯大模型没有同一报价快照；FlyEval 的电机价格也不是整机成本。

这项比较测的是**在任务条件已明确时，解析和最终配置是否可核验、按同一模型是否达标**。它不测试 FlyEval 的真人多轮澄清。要研究澄清作用，需要另设歧义任务、人工确认过程和专家标注。若用于论文，50 条任务必须经过专家审核，并最好加入“相同候选目录供大模型选择”的对照组，以区分零件检索带来的优势和排序方法本身的优势。

## 运行

要求本机 WAMP PHP 5.5、只读本地测试数据库和模型配置。脚本调用现有只读 `run_engine.php`、`run_forward.php`，关闭选型日志；模型密钥不会写入结果。运行前确认 MySQL 指向本地测试库，不能指向生产库。

```powershell
$python = 'C:/Users/20584/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $python tools/design_benchmark_50/run_benchmark.py validate
& $python tools/design_benchmark_50/run_benchmark.py flyeval --resume
& $python tools/design_benchmark_50/run_benchmark.py pipeline --resume
& $python tools/design_benchmark_50/run_benchmark.py llm --resume
& $python tools/design_benchmark_50/run_benchmark.py report
& $python tools/design_benchmark_50/render_comparison.py
```

也可使用 `both --resume` 顺序运行三组。`--limit 1` 可用于单条烟测。输出位于 `artifacts/design-benchmark-50/`，每条原始结果单独保存，`report.json` 和 `report.md` 为汇总，`configuration_comparison.md/.csv` 为 FlyEval 与纯大模型的逐项并排配置，`designs.md` 展示三组配置。`expert_review_template.csv` 将完整链路与纯大模型两组方案随机标为 A/B，给专家填写兼容性、可接受性及失败原因；`expert_review_key.json` 保存对应关系，不应交给盲评专家。`--resume` 会跳过已有结果；要重跑某个案例，应先归档并移走对应的结果文件，保持论文所用版本可追溯。

## 投稿前补证

- 由至少两名工程专家审核 50 条任务的合理性、任务覆盖和可能的无解情形，并冻结任务集。
- 增加同库候选排序对照，单独评估大模型需求解析和澄清，避免把目录访问差异当作推荐算法增益。
- 对两组配置进行盲评，记录可装配性、可采购性、约束遗漏和专家接受率。
- 从各领域抽取代表性配置开展台架或飞行实验，报告“计算可行但实测不达标”的比例；没有实测时只报告软件模型预测。

## 同一模型、同一完整数据库的新增对照

`run_same_catalog.py` 在隔离输出目录 `artifacts/same-model-same-catalog-20261105/` 运行配对实验，不覆盖上述旧结果：

1. 冻结本地 `remodel_uavprop10k_test` 全表、可用曲线、已核验价格、电池模型及代码哈希。
2. 使用生产解析提示词和当前配置模型解析一次任务，保存请求和原始响应，两组共享该解析结果。
3. A 将共享参数交给 V2 默认选型算法，取首选；B 使用同一个模型及完整候选表自行选择精确候选 ID，并设计容量和机架尺寸。
4. B 不接触 V2 排序、任务评分或后验评估反馈。统一评估器在两组选择结束后复算，不改变任何方案。
5. 汇总全部固定任务的 Top-1 预测达标率、质量预算及配置差异，保留失败。此实验没有台架/实飞或专家结论。

在网站目录 `rflysim.com` 下运行：

```powershell
& $python tools/design_benchmark_50/run_same_catalog.py --limit 1 --workers 1
& $python tools/design_benchmark_50/run_same_catalog.py --workers 6
& $python tools/design_benchmark_50/run_same_catalog.py --report-only
```

脚本自动续跑并复用已保存的模型响应。冻结后修改实验代码会终止续跑，以免混合协议。只有 API/传输失败可重试一次，JSON、选择和性能错误均不重试。`report.md/.json` 为汇总，`configuration_comparison.csv` 每条任务各两行；`records` 保留完整配置与评估请求/响应，`calls` 保留模型输出和用量，`manifest.json` 与 `database_verification.json` 用于复核模型设置、数据和代码版本。API 密钥不写入结果。

该对照固定使用数据库模式 9 和 V2 默认用途权重；并未启用多轮澄清或从解析结果中再调节偏好权重。电池容量和机架尺寸为设计参数，不是从独立电池商品表中选择。首次试跑记录保留在同一冻结协议下，完整运行包含该任务，不因结果好坏重复采样。
