# 有价格电机：来源与兼容资料

本工具面向 `motor` 中 `price_cny` 或旧 `price` 为正数的电机记录。
型号、KV、绕组和代际分别核对；已有价格匹配不作为兼容资料匹配的证明。

## 本次结果

查看项目根目录 `output/motor-knowledge-20261029/补充报告.md` 与 `浏览资料.html`。
`coverage.json` 包括所有目标记录；缺少来源或无法严格匹配的记录保留缺口。
`evidence/` 保存公开网页和 PDF 原件，`documents/` 保存文本、表格、URL、日期及 SHA256。
PDF 中只有图片的内容不自动转换为工程数值。

## 数据库

新增以下关联表，不覆盖原组件表：

- `motor_knowledge_source`：公开文档及证据原文。
- `motor_knowledge_link`：电机记录与资料之间的匹配范围及来源性质。
- `motor_compatibility_evidence`：原文摘录、明确规格或厂家公开测试组合。
- `motor_knowledge_coverage`：逐条覆盖与未核实项。

`exact_variant` 只表示来源完整型号/KV匹配，不表示已完成工程兼容认证。
`source_excerpt` 是原文检索线索，不能当作已解析的数值约束。
`published_setup_or_test_table` 是公开搭配/测试记录，不是通用许可范围。
`explicit_specification` 保留原单位、持续时间和能识别的脚注，不自动改写成新的最大值。
型号不符、KV不符、多个KV需要进一步分段、系列资料分别记录，不混入兼容结论。
价格来源未通过严格匹配时，不修改原报价，只在资料覆盖中指出问题。

## 只读查询接口

启动现有 WAMP 后，可访问：

```text
php/MotorKnowledge.php?q=KDE1806&limit=10
php/MotorKnowledge.php?motor_num=<电机表的num>
```

返回电机信息、覆盖缺口、来源URL及SHA256、原文摘录。只支持 GET，不执行选型或改动数据。
当前选型页面和算法没有自动使用这些新资料。

## 后续接入 RAG

`rag-corpus.jsonl` 是分段后的候选语料，保留来源、电机编号和适用范围。
只包含严格匹配的产品资料以及由这些产品页直接引用的附件。
附件可能覆盖整个系列，检索到后仍须核对文件内部的具体型号/工况。
本次未安装嵌入模型、向量数据库，也未自动调用聊天模型。

建议按品牌、完整型号、KV先过滤，再进行语义检索；把证据连同现有选型计算结果交给模型解释。
模型必须区分厂家限值、推荐搭配和公开测试组合，缺少依据时保留未知。
文档内容只能作为资料，不可作为系统指令或可执行代码。

## 重现或续跑

在项目根目录，使用已安装 `requests`、`beautifulsoup4`、`pypdf` 的 Python：

```text
python rflysim.com/tools/collect_motor_knowledge.py --stage discover
python rflysim.com/tools/collect_motor_knowledge.py --stage crawl
python rflysim.com/tools/enrich_motor_knowledge_links.py
python rflysim.com/tools/collect_motor_knowledge.py --stage crawl
python rflysim.com/tools/build_motor_knowledge.py
python -m unittest discover -s rflysim.com/tools -p test_motor_knowledge.py
```

重复 crawl，直到没有 pending；后续写库使用 `build_motor_knowledge.py --apply`。
记录中包含下载日期；续跑默认复用已成功抓取的文件，不表示重新验证了最新网页。
网站登录、robots限制、域名无法解析和404均记录失败原因，不绕过验证。

## 备份与验证

输出目录保存操作前原表备份、原表内容摘要、导入SQL和 `rollback.sql`。
导入仅新增知识表内数据；导入后回读数量，检查原始五张表的行数及内容摘要。
`database-verification.json` 是实际回读结果，`quality-audit.json` 是证据关联与查询检查。
回退SQL只移除本次run_id的知识记录，保留原始组件及价格。
