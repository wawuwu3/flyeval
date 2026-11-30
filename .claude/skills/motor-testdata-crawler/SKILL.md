---
name: motor-testdata-crawler
description: 爬取无人机电机/螺旋桨官网测试数据并统一导出标准 CSV。先侦察页面数据形态——区分「可直接爬取的 JSON / HTML 表格」还是「图片型（数据表截图或拉力曲线）」；若是图片，先把所有候选图片批量下载，再逐张读图转录数值；最后归一到统一 schema 输出 CSV。当用户提到「爬取电机测试数据」「爬官网测试数据」「拉力/推力测试数据」「电机螺旋桨数据转csv」「T-MOTOR/好盈官网数据」「测试数据整理成csv」时激活。
---

# motor-testdata-crawler

从电机/螺旋桨厂商官网抓取测试数据，**自动区分数据交付形态**并分流处理，最终产出统一格式 CSV，可直接对接 FlyEval 选型库。

## 核心思路：先分类，再分流

给定产品页 URL，第一步永远是**侦察分类**，判断测试数据是哪种形态：

| 形态 | 特征 | 处理路径 |
|---|---|---|
| `html_table` | 数据在 `<table>` 里（如 T-MOTOR 老平台可"另存 xls"） | 直接解析 → 规范化 |
| `embedded_json` | 数据在内嵌 JSON / XHR 接口里 | 直接解析 → 规范化 |
| `images` | 数据是**图片**（数据表截图 / 拉力曲线图） | **先下载全部图片 → 再逐张读图转录** → 规范化 |
| `manual` | 未识别（可能 JS 动态渲染） | 人工确认（见 references/site_notes.md） |

**结构化数据（表格/JSON）优先于图片**，因为保真度更高；图片型是兜底路径。

## 工作流程

假设脚本目录为 `<SKILL>/scripts`，AI 应按 `SKILL.md` 实际所在目录解析，不要写死用户名。
建议在 scratchpad 或用户指定目录下建一个工作目录（如 `crawl_MN5008/`）存放中间产物。

### 第 0 步 · 侦察分类（必做）

```bash
python <SKILL>/scripts/recon.py "<产品页URL>" --out recon.json --dump-dir _recon_dump
```

看终端打印的「建议路径」，据此进入下面对应分支。`recon.json` 含所有表格/JSON/图片候选及命中原因。

### 分支 A · 直接路径（html_table / embedded_json）

1. `recon.py` 已把疑似测试数据的表格落盘为 `_recon_dump/table_*.csv`、JSON 落盘为 `_recon_dump/json_*.txt`。
2. 查看这些文件，理解列含义（对照 `references/csv_schema.md`）。
3. 把它整理成**中间 JSON**（格式见 csv_schema.md），或直接改造成脚本能吃的形状。
4. 规范化输出：
   ```bash
   python <SKILL>/scripts/normalize_to_csv.py 中间.json -o 结果.csv
   ```

### 分支 B · 图片路径（images）—— 用户重点关注的流程

**B1. 先把所有候选图片下载下来**（这一步一次抓全，不边下边认）：

```bash
python <SKILL>/scripts/download_images.py --recon recon.json --out-dir images/ --only-likely --min-bytes 20000
```

- `--only-likely`：只下 recon 标记疑似测试数据的图；想全量下就去掉它。
- `--min-bytes 20000`：过滤 logo/图标等小图。
- 产出 `images/manifest.csv|json`：本地文件 ↔ 原始 URL ↔ 尺寸 ↔ 是否疑似。

**B2. 再逐张读图转录数据**（此步靠 AI 视觉，非脚本）：

- 读 `images/manifest.json`，对每张 `likely_testdata=True` 的图，用 **Read 工具打开图片**。
- 判断图片类型并转录（规则见 `references/csv_schema.md`「转录精度约定」）：
  - **数据表截图** → 逐格照抄进中间 JSON（`data_source_type: image_table`），保留原始有效位数。
  - **拉力曲线图** → 按坐标轴刻度估读（`data_source_type: image_chart`），并在 `notes` 注明"曲线估读，精度有限"。能找到数据表就别用曲线。
- 每个「电机+桨」组合写一个中间 JSON 文件。

**B3. 规范化输出**：

```bash
python <SKILL>/scripts/normalize_to_csv.py img_MN5008.json [更多.json] -o 结果.csv
```

## 脚本清单

| 脚本 | 职责 |
|---|---|
| `scripts/recon.py` | 抓页面 → 分类（table/json/image/manual）→ 落盘疑似数据 + 出 recon.json |
| `scripts/download_images.py` | 按 recon/URL 列表批量下载图片 + 生成 manifest（图片路径第一步） |
| `scripts/normalize_to_csv.py` | 中间 JSON → 标准 CSV（列名对齐、单位归一、派生补算），支持多文件合并 |

## 输出

统一标准 CSV，列定义见 `references/csv_schema.md`。核心列：
`brand, motor_model, prop_model, config, data_source_type, throttle_*, rpm, thrust_gf, torque_Nm, voltage_V, current_A, elec_power_W, efficiency_gf_per_W, temperature_C, notes`。

`data_source_type` 会标明每行来自表格、JSON 还是图片（表/曲线），便于后续判断可信度。

## 依赖

脚本仅用 `requests + lxml + pandas`（环境已具备），无需 bs4/html5lib。读图尺寸用到 `PIL`（可选）。
若缺依赖：`python -m pip install requests lxml pandas pillow`。

## 注意事项

- **合规**：仅抓取公开产品页测试数据，遵守站点 robots 与使用条款，控制请求频率。
- **精度诚实**：图片估读的数据必须标注来源与精度局限，绝不冒充原始高精度测量。
- **动态渲染**：`recon.py` 只解析静态 HTML。若判 `manual` 或抓不到图，优先在浏览器 Network 找返回数据的 XHR 接口直接拉 JSON；退而求其次再把图片链接手动喂给 `download_images.py --urls-file`。细节见 `references/site_notes.md`。
- **站点经验**：新站点抓完后，把形态与要点回填到 `references/site_notes.md`，逐步沉淀。
- 仅在需要站点适配细节时才读 `references/site_notes.md`；仅在整理字段/单位时才读 `references/csv_schema.md`。
