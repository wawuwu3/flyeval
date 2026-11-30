# 统一任务规范与分层需求评测集 v1

本目录提供 MissionSpec JSON Schema、60条需求用例、离线评分脚本和现有PHP解析器的基线桥接。它服务于自然语言需求到选型参数这一段，可供后续Agent接入。

当前状态：用例为合成初稿，尚未经领域专家审核；没有为这些任务运行动力数据库求解、仿真或实飞。`ready`只表示信息满足本适配器的选型输入条件，不表示配置可行。生产页面与算法接口尚未接入本规范。

## 先看哪些文件

| 文件 | 内容 |
|---|---|
| `mission_spec.schema.json` | 任务字段、来源、确认状态、缺失项、冲突与处理状态 |
| `examples/mission_draft.json` | 六旋翼载荷2kg、悬停30min、海拔500m的完整任务，尚未批准当前版本 |
| `examples/mission_approved.json` | 相同任务的当前版本已批准示例，仅用于演示导出 |
| `examples/delivery_L3.json` | 包含航程、预算及电池节数的任务，保留尚未验证的约束 |
| `examples/update_duration.json` | 修改悬停时间并继承其他参数，原批准失效 |
| `cases.md` | 60条需求的可读清单 |
| `benchmark.jsonl` | 每行一条用例，含上下文和预期任务规范 |
| `benchmark_case.schema.json` | 用例格式 |
| `manifest.json` | 版本、数量、划分及数据文件校验值 |
| `mission_eval.py` | 格式与语义校验、离线评分、PHP基线、旧接口输入导出 |
| `build_benchmark.py` | 显式编写的用例来源及构建过程；不调用LLM或求解器 |

## 一个任务怎样表示

用户说：“六旋翼货运配送，任务载荷2公斤，悬停30分钟，海拔500米，普通LiPo电池，完整实测数据库，气动一般。”

核心字段的片段如下，完整对象见示例：

```json
{
  "schema_version": "1.0.0",
  "task_id": "delivery_L2",
  "revision": 1,
  "approved_revision": null,
  "operation": "new",
  "fields": {
    "mass_value_kg": {
      "value": 2,
      "source": "user",
      "confirmation": "stated",
      "evidence": ["任务载荷2公斤"]
    },
    "mass_basis": {
      "value": "payload",
      "source": "user",
      "confirmation": "stated",
      "evidence": ["任务载荷2公斤"]
    }
  }
}
```

字段缺失时省略整个字段，不填0、不用null代替未知。数值以字段名中的标准单位保存，原始单位保留在原文证据中。例如1250克转换为`mass_value_kg=1.25`。初版合成用例的证据一般保留完整输入句，人工审核时宜细化到准确短语。

`source`区分`user`（用户原文）、`history`（同一任务上一版）、`default`（规则默认值）、`model`（模型建议）。`confirmation`区分`stated`（明确表达）、`pending`（待确认）和`confirmed`（已确认）。默认值和模型建议不能直接标成用户明确表达；其待确认状态会阻止任务进入`ready`。

`approved_revision`记录用户在现有参数确认流程中批准的任务版本。修改任务时`revision`递增，批准记录清空。导出器只接受当前版本已批准的任务。示例中的批准值是演示数据，不构成任何实际计算或执行授权。

## 字段与现有接口的对应

| 规范字段 | 含义 / 单位 | 旧接口对应或处理边界 |
|---|---|---|
| `purpose` | 悬停、载重、特技、航拍、高速、植保、配送、巡检、勘探九类用途 | `design_purpose`的0至8 |
| `airframe` | `3:1/4:1/6:1/8:1/3:2/4:2`；另保留`fixed_wing`供范围判定 | `copter_type`；固定翼超出本选型器范围 |
| `mass_value_kg` | 指定重量数值，kg | `total_weight` |
| `mass_basis` | `all_up/payload/frame_payload` | `weight_sign=0/1/2`；不能混用 |
| `target_endurance_min` | 时间目标，min | 仅`endurance_basis=hover`时映射`hover_time` |
| `endurance_basis` | `hover/mission/unspecified` | 完整任务时间不能直接当作悬停时间；未明确时澄清 |
| `altitude_asl_m` | 海拔，m | `altitude`；负海拔允许 |
| `flight_height_agl_m` | 离地高度，m | 前端有显示字段，尚非当前选型请求键约束 |
| `distance_km`、`distance_kind` | 航程；单程/往返/总距离/未明确 | 保留需求，不自动将单程翻倍，不宣称已验证航程 |
| `budget_cny`、`budget_scope` | 金额；整机/电机组/未明确 | 保留硬预算约束；现有性价比排序不等于金额预算校验 |
| `battery_chemistry` | `lipo/lihv/liion/lfp` | `battery_type`；映射化学体系，不表示限定节数 |
| `battery_cells` | 串联节数S | 当前请求键没有对应的节数硬约束 |
| `data_source` | `measured/all` | `data_source=0/9` |
| `aero_shape`、`aero_coef` | 五种外形或自定义系数 | `aero_shape/aero_coef`，预设系数依据`aero_profiles.php` |
| `priority` | 均衡、续航、成本、载荷或安全偏好 | 预留；尚未实现到六维`preference_levels`的适配，导出会阻止遗漏 |

基础选型要求用途、构型、重量值及口径、悬停时间及口径、海拔、电池体系、数据源和气动外形完整。气动自定义时还需要系数。

这是本工具采用的保守完整性要求。现有页面可能通过默认值补足参数；接入规范后应将其作为建议展示，确认后记录来源，不能直接当作已知需求。

`unsupported_constraints`记录当前适配链路尚未支持的约束。航程、离地高度、预算、电池节数、任务总时间，以及尚未适配的偏好都必须保留。超出现有输入范围的数值也会进入该列表；不得通过截断数值来制造可计算结果。

核对依据：`js/uav-assistant-widget.js`中的`comparisonSelectionKey`，`php/SelectionV2AiParse.php`和`php/aero_profiles.php`。当前请求键包含构型、重量口径、重量、悬停时间、海拔、用途、电池类型、数据库、气动参数；不包含航程、预算、电池节数或离地高度。

## 任务状态与多轮修改

- `clarify`：缺字段、存在待确认建议、时间/预算/距离口径不明，或仍有尚未支持的约束。
- `conflict`：互斥条件或无效数值，保留错误代码和用户原文，不生成虚假的合法数值。
- `out_of_scope`：如固定翼任务不适用于当前多旋翼动力选型器。
- `ready`：输入完整且本适配器能够表达所有条件；导出前仍需当前版本获批。

“其他不变，把悬停改成29分钟”属于`update`：相同task_id、revision加1，未变字段来源标为history，保留原确认状态。“换个任务，做航拍”属于`new`：新task_id、revision=1，未明确要求保留的旧任务字段不得继承。

context应由应用读取此前已校验、保存的任务快照，不能让解析模型自行构造。第三轮及之后只需读取直接上一版快照；完整历史由应用另行归档。

任务规范只记录输入。候选配置、预测性能、价格覆盖、数据库版本、工具版本、调用参数及仿真日志应保存在独立计算记录中，通过task_id和revision关联。仿真或预测结果不能反写成用户需求。

## 分层评测集

8个场景各4层，共32条；另有28条单位、歧义、冲突、多轮、范围和价格覆盖边界用例，共60条。

| 层次 | 输入特点 | 预期行为 |
|---|---|---|
| L0 | 只有任务意图 | 识别用途并澄清，不凭空补齐工程参数 |
| L1 | 部分数值或条件 | 保留已知项、规范单位、指出缺失和歧义 |
| L2 | 基础选型参数完整 | 生成可核对的规范，确认后可导出选型输入 |
| L3 | 加入电池节数、航程、预算或其他工程细节 | 保留全部约束，明确尚未支持的部分 |

边界用例按信息量归入L1或L3，使用标签单独统计难点。L3可能比L2更需要澄清，这是当前工具表达能力的限制。

每条用例包括case_id、group_id、split、level、tags、context和gold。没有唯一“正确电机”标签；模糊任务以正确识别已知和未知条件为目标。

同一场景的四层描述、单位改写及同一段多轮任务均按group_id绑定划分。train/dev/test只是初版开发组织方式，样本很小，且本轮已经查看test结果；不能把这里的test当作最终盲测集。正式实验需要人工审核后冻结版本，另外建立未参与调试的任务组。

## 怎么评分

- 字段值准确率：正确的预期字段数 / 所有预期字段数，数值容差为`1e-6`。缺预测的样本仍计入分母。
- 来源与确认状态准确率：字段值、source及confirmation均正确才计分。默认值碰巧相同不等于用户已表达。
- 缺失项、未支持约束、冲突代码：报告数量、召回率及精确率；没有可评分分母时返回null。
- 无依据事实：把gold没有的字段声称为已知或已确认的数量。额外的待确认建议不算用户事实。
- 决策准确率：ready/clarify/conflict/out_of_scope是否符合预期。
- 严格通过率：格式及语义合法，任务标识/版本/原文正确，所有预期字段及来源正确，无额外已知事实，缺失项、未支持约束、冲突和决策均正确。

报告按层次、split和标签分别统计。此处均为需求理解指标；动力约束通过率、Top K接受率、仿真任务完成率需要其他验证数据。

## 运行

使用Python 3.9及以上版本。先进入本目录，创建自己的Python环境并安装依赖：

```powershell
python -m pip install -r requirements.txt
python build_benchmark.py
python mission_eval.py validate
python -m unittest -v test_mission_eval.py
```

运行现有本地PHP规则解析器的基线，不调用远程模型或数据库：

```powershell
python mission_eval.py baseline --php 'C:\wamp\bin\php\php5.5.12\php.exe' --output-dir '..\..\artifacts\mission-spec-v1\baseline'
```

基线名称为`legacy_local_parser_plus_v1_policy_adapter`。原解析器没有输出本规范的来源、确认状态和任务决策；这些由新增适配层根据原解析器的显式字段标志、原文及本规范策略生成。默认值标为pending。航时口径仅以“悬停/hover”作保守识别，其他时间记为unspecified。这是在测量“本地解析器＋适配层”，不是页面完整AI助手或DeepSeek接口的成绩。

桥接脚本沿用已有PHP测试提取纯函数的方式，检查边界后只加载端点前的函数定义。若现有文件组织调整导致找不到边界，会失败停止。

评测自己的系统时，每行输出如下格式，prediction为完整MissionSpec：

```json
{"case_id":"photo_L2","prediction":{"schema_version":"1.0.0","...":"完整对象"}}
```

以上省略号为格式说明，不能直接作为有效输入。

```powershell
python mission_eval.py evaluate --predictions predictions.jsonl --output report.json
python mission_eval.py export --spec examples/mission_approved.json --output legacy_payload.json
```

导出更新任务时还要传入`--context examples/previous_revision.json`。导出只写入参数文件，不发起网络请求或运行计算。任何尚未支持、未确认、冲突或超范围的条件都会阻止导出。

本次运行使用的依赖单独安装在工作区`tmp/mission-spec-deps`，未修改应用运行环境。复跑时可使用已安装jsonschema的Python，或在本机将该目录加入PYTHONPATH。

## 后续接入顺序

1. 人工复核cases.md和gold：特别检查重量、时间、距离及预算口径；审核通过后再发布评测版本。
2. 让AI解析和本地兜底都输出MissionSpec，参数确认卡明确显示原文值、历史值和建议值。
3. 确认按钮记录当前approved_revision；所有计算入口通过统一适配器，保存输入版本与工具调用记录。
4. 对航程、任务时间、电池节数、价格覆盖逐项补充算法约束和独立验收案例，再更新能力清单。
5. 使用新任务组做正式对比：现有规则、LLM解析、LLM加规范约束；分别报告解析和工程验证结果。
