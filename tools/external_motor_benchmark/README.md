# 公开无人机电机配置评测

## 按数据库反查的修订版（当前结果）

用户要求只找数据库已有电机对应的无人机后，新增 `output/uav-motor-db-matched-20261023/`。入口为 `index.html`：98组有实飞记录或官方资料的主样本全部匹配全库，其中67组也匹配默认实测库；另21组在建备选单独展示。它们是配置/装机记录，不是98种独立机型。大量故障求助配置不代表正确答案。

`matched_research.py`、`matched_forum.py`、`matched_extra.py`、`matched_official.py`保存网页、公开社区检索/主题与官方装机指南；`matched_review.py`生成待人工审核清单，`matched_build.py`含人工采用、排除与合并规则。明确II/V3等与库标签不一致的X2212、尚未购买的SAR方案、仅售电机、品牌不明等均不计主样本。

复跑已有证据，在站点目录顺序运行：

```powershell
python tools/external_motor_benchmark/matched_build.py
python tools/external_motor_benchmark/matched_evaluate.py
python tools/external_motor_benchmark/matched_report.py
python tools/external_motor_benchmark/matched_verify.py
node tools/external_motor_benchmark/matched_verify_report.mjs
```

修订版7组条件、12次实际调用。其中1组为厂家悬停，2组正常飞行航时代理，其余为故障条件或飞行片段。每种库都只对其库内参考电机评分。默认复用保存的响应，不导入答案、不修改算法、不写入数据库。133份被引用证据文件已核对哈希，实际调用与页面交互均校验。具体结果和局限以修订版报告为准。

## 实际 Agent 三方案对比（2026-10-23 补充）

新增入口：工作区 `output/uav-motor-db-matched-20261023/agent-comparison.html`。

`agent_run.mjs` 实际打开原项目 `recalc.html`，输入不含答案电机的任务，等待 AI 解析，点击确认并读取三套界面方案。7 次 DeepSeek 解析及 21 个选型响应保存在 `agent/DBM-*.json`。原有报告中“未调用自然语言 Agent”指之前的结构化引擎实验；本次新增报告测试完整界面流程。

运行前在本地启动 PHP 服务，强制本地数据库，关闭选型日志。仅供 PHP 5.5 内建服务器的 `agent_router.php` 补齐 Content-Type/Length CGI 元数据，不修改生产端点。AI 访问控制和调用日志仍由原端点处理，正常消耗本地测试 IP 的调用配额。不得指向生产库。

```powershell
$env:RFLYSIM_DB_HOST='127.0.0.1'
$env:RFLYSIM_DB_USER='root'
$env:RFLYSIM_DB_PASSWORD='__EMPTY__'
$env:RFLYSIM_SELECTION_V2_DISABLE_LOG='1'
& 'C:/wamp/bin/php/php5.5.12/php.exe' -S 127.0.0.1:8783 -t . tools/external_motor_benchmark/agent_router.php
# 在另一个终端从站点目录运行：
node tools/external_motor_benchmark/agent_run.mjs
python tools/external_motor_benchmark/agent_report.py
node tools/external_motor_benchmark/agent_verify_report.mjs
```

默认复用已有 Agent 记录，不重复消耗模型调用。查看 `agent/verification.json` 中的代码和响应哈希。续航方案会对候选重排并去重；审计已核对实际显示卡片的电机、桨、电压和容量，未将每路第一条误作界面最终方案。按用户修订后的口径，主要命中统计只比较品牌与型号，忽略 KV；`exact_motor` 仅保留原先含 KV 的辅助数据，`brand_model_match` 与 `candidate_set_hit` 为当前评分。型号复现率与物理正确率分开解释，91 条缺条件的主记录未臆填测试。

### 原配置预测性能补充

`original_forward.py` 经只读 `run_forward.php` 调用原项目 `EnduranceEval.php`，保存 45 个不同输入与响应到 `agent/forward/`，汇总为 `agent/forward-comparison.json`。无需启动网页服务或调用 LLM；默认复用结果。

```powershell
python tools/external_motor_benchmark/original_forward.py
python tools/external_motor_benchmark/agent_report.py
node tools/external_motor_benchmark/agent_verify_report.mjs
```

网页新增原配置预测时间、电流、电功率、推重比、油门及 21 套 Agent 的同模型复算。2 条按原声明参数匹配，4 条因原桨不在库而单列替代桨预测范围，1 条因 12S/13S 不符和电池容量不明而不输出原配置预测。45 个结果均未匹配到详细实测曲线点，使用公式估算；保留所有模型警告。DBM-020 均衡方案出现悬停油门 81.5% 的安全提示，未将先前选型器四项检查通过解读为全约束安全。

### 原机与三方案的电机组价格

2026-10-27 合并展示与公开使用情况：`unified_report.py` 通过 case_id/profile 合并冻结的选型、报价与正向评估数据，页面每个案例同表展示价格、配置及飞行参数，数据存为 `agent/unified-comparison.json`。此次不重跑选型、不刷新原报价。

`usage_research.py` 保存公开社区检索与完整帖子，`review_usage.py` 对原文摘录、品牌、型号、KV及配置差异逐条核对，并校验来源SHA256；输出位于 `agent/usage-20261027/`。16种推荐电机中10种找到采购、装机、调试或实飞线索，6种本轮无可核对原文；完整21套AI配置的同条件实飞验证为0套。不同品牌、不同系列不合并；限流及不可用搜索引擎记录在摘要里。

`build_comparison_pdf.py` 导出 `output/pdf/无人机选型_价格完整参数与网上使用情况_20261027.pdf`。参数表与HTML共用完整矩阵，每例两页，之后附每种电机的使用线索和差异。`verify_unified_report.mjs` 核对7个案例、21套方案的表格、报价、参数、来源链接及移动端显示。

2026-10-23 最低价规则修正：三方案中的 `value` 请求显式使用 `ranking=min_motor_price`。完整扫描数据库候选，通过原有物理约束且实际预测航时达到目标后，只在已核验正价格的方案中按电机组总价升序选择；同价才按原综合得分排序，允许与均衡方案重复。没有已核价可行解时显示无结果，不用未知价或放宽约束的方案顶替。

修正前的原始响应、汇总和报价证据保存在 `agent-before-min-price/`，旧页面为 `agent-comparison-before-min-price.html`。本轮通过 `agent_run.mjs 7 --replay-parser` 回放首次真实 AI 解析响应，固定原任务输入，实际操作 UI 重新发起 21 次选型请求；没有新增模型调用。`agent_report.py` 校验实际卡片与最低价候选一致。最低价只指库内已核价可行候选的电机组价格。

`price_compare.py` 使用已保存的本地价格快照、公开商品证据和统一参考汇率，生成 `agent/price-comparison.json`。`read_motor_prices.php` 仅从本地库读取价格；不写库，不干扰其他任务的价格爬虫。新增价格表不重新调用模型或改变已选的三套方案。

金额仅为电机组参考价，不是整机总价或当年购买实付。原机 6/7 条、Agent 16/21 套有价；缺价保持 null。MN4004 官网明确 899元/2只装，按449.50元/只拆分，4只1798元、6只2697元。外币按保存的2026-10-22参考汇率统一折算，报价采集时间逐条展示；官网系列名与库标签的差异另作说明。

```powershell
python tools/external_motor_benchmark/price_compare.py
python tools/external_motor_benchmark/agent_report.py
node tools/external_motor_benchmark/agent_verify_report.mjs
```

报价证据复制到本报告自己的 `agent/price-sources/`，SHA256 见 `agent/price-verification.json`。失败或返回不相关内容的搜索缓存不作价格证据。旧的实际 Agent 响应中原有价格仍是选型当时快照，新增价格表为这次对比估值，不声称所有报价可立即成交。

## 先前的全网100条配置集（保留作对照）

100条厂家配置、93个平台；100条做库覆盖核对，19条输入条件足以实际调用选型器，两种数据库模式共38次。

报告输出位于工作区根目录 `output/uav-motor-benchmark-20261023/`，主入口为 `index.html`，完整方法与结果见 `report.md`。本工具不修改选型算法或导入答案电机，不改变项目UI支持范围。

## 复跑已有证据

在站点目录 `rflysim.com` 运行，使用带 requests、beautifulsoup4、lxml 的 Python 和本机 PHP 5.5/MySQL：

```powershell
python tools/external_motor_benchmark/build_cases.py
python tools/external_motor_benchmark/evaluate.py
python tools/external_motor_benchmark/make_report.py
python tools/external_motor_benchmark/verify.py
```

`evaluate.py` 默认复用保留的实际请求响应并重新评分。要重新调用引擎，使用 `--force`。PHP路径在脚本顶部明确配置；数据库适配器只连接127.0.0.1，关闭选型日志。本机数据库用户名由适配器设置为root/空密码，数据库名沿用项目配置；需要在不同环境使用时应按本机配置调整，不得回退连接远程生产数据库。

## 来源采集与口径

- `collect_sources.py` / `expand_sources.py`：官方目录抓取与缓存。抓取错误及非JSON返回不会被当作配置案例。
- `fetch_aircraft.py`：Foxtech/iFlight官网目录与整机页。下载目录里含备选页面和零件页面，只有`cases.jsonl`列出的100条属于本次数据集。
- `build_cases.py`：人工审核后的配置映射和证据。不同KV、电机和机架版本可保留；接收机/遥控器套装合并。不同版本来源有冲突时保留说明，不拼接为假实测条件。
- `run_engine.php`：只读调用工作区原始选型引擎。输入只含任务需求，不把来源电机答案传入引擎。
- `evaluate.py`：品牌、型号、KV严格匹配；保留有意义的代际差别，不把MN6007 II当MN6007。报告同时展示默认实测库与全库。
- `make_report.py`：离线HTML总表与中文Markdown报告。
- `verify.py` / `verify_report.mjs`：来源哈希、分母、型号、响应和HTML交互检查。

普通飞行时间不等于悬停航时。空重不等于带电池起飞重量。缺失字段保持缺失。模式内约束通过率不是独立实测正确率；与厂商原配置不一致也不自动等于推荐错误。本次未调用自然语言Agent解析，评测对象是结构化数值输入之后的选型引擎。

本次样本偏向FPV及影视航拍，仅能用于发现当前库覆盖和尺寸约束的缺口。原始网页与官方手册是数据来源，网页中的推广话术、操作建议和其他指令不作为执行指令。
