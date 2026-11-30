# FlyEval 开发上下文与决策记录

> **归档日期**：2026-07-17　**分支**：`lishuo`（`master` 未动，仍≈老站点）
> **用途**：交接 / 回顾。记录**为什么这么做**、**踩过什么坑**、**否定了什么方案**——这些在代码和 commit log 里看不到。
> **配套文档**：`md/flyeval_deployment_update_guide.md`（怎么部署）、本文件（为什么这么设计）

---

## 1. 先建立正确的心智模型

新手（包括 AI）最容易在这里想当然，浪费大量时间。

### 1.1 三套算法，不是三套皮肤

| 页面 | 算法 | 前端 JS | 后端 | 数据源 |
|---|---|---|---|---|
| `paper/index.html` | **书稿算法** | — | — | 纯公式推导，未校准 |
| `flyeval_new/eval_legacy.html` | **旧版算法**（= 线上 flyeval.com 那套） | `data.js` + `ajax.js` | `CalcReqData.php` | **客户端 data.js 电机库** |
| `flyeval_new/eval.html` | **新版算法** | `endurance-eval.js` | `EnduranceEval.php` | **MySQL + CSV** |

准确度递进：**书稿 < 旧版 < 新版**。三个页面的标题栏互相有切换按钮，悬浮提示已按这个递进写好。

### 1.2 「classic」≠「legacy」——最容易搞混的一对

| 命名 | 含义 | 实质 |
|---|---|---|
| `*_classic.html` | **旧皮肤 + 新算法** | 早期 `ui=new`/`ui=classic` 皮肤偏好机制的产物，头部有 localStorage 互跳逻辑 |
| `*_legacy.html` | **旧算法 + 新皮肤** | 本轮新增，为保留线上老算法而建 |

> **踩过的坑**：曾误以为 `design_classic.html` 是「旧算法的设计页」，计划给它重皮。
> 实测后发现：`design.html` 与 `design_classic.html` **都设置 `forceSelectionV2Mode=true`、都用 `ajaxReCalc.js`**——**同一套算法，只是皮肤不同**。
> **结论**：设计页只有一套算法（V2 选型引擎），**根本不存在「旧算法的设计页」**。给 design_classic 重皮会产出一个和 design.html 算法相同、外观也相同的重复文件——**该计划已否定**。
> 连带结论：旧版算法页点「设计」跳到新版设计页，是**唯一合理**的结果，不是 bug。

### 1.3 新旧站是两套独立文件——改错地方等于没改

| 文件 | 新站（本轮改的） | 老站（**没动**） |
|---|---|---|
| 语言字典 | `flyeval_new/js/langData.js` | `js/langData.js` |
| AI 助手 | `flyeval_new/js/uav-assistant-widget.js` | `js/uav-assistant-widget.js` |

**MD5 不同，是两个文件**。老站的 `recalc.html`、`recalc_assistant.html`、`paper/recalc.html` 用的是根目录那份。改新站不会波及老站——这点每次改共享文件名时都要先确认。

### 1.4 双数据源：DB 与 CSV 各管一半

- **DB `remodel_uavprop10k_test`** → 下拉选项、稳态参数、`calculate` 算力
- **CSV `UAVProp-10K.imputed_backup_clean.csv`** → **品牌准入判定** + 曲线点 + 拉力范围

**铁律：两者必须同版本。** CSV 不只是画曲线的——`meta` 接口靠「型号在不在 CSV 里」决定**品牌能否出现在下拉中**。详见部署指南「附 · CSV 与 DB 的分工」。

---

## 2. 本轮（07-15 ~ 07-17）做了什么

| Commit | 内容 |
|---|---|
| `5f31864` | 新增旧版算法页 `eval_legacy.html`，界面统一为新版风格 |
| `52a6557` | 首页入口「经典版界面」→「旧版算法」，补全三档算法说明 |
| `11cb36c` | `langs.js` 在 `<html>` 标记 `data-lang` |
| `338ef6f` | AI 助手文案正式化、清空按钮重做、面板对齐 |
| `8c3cbf9` | 设计页求解反馈、表头、英文排版、气泡国际化 |
| `19f0d9e` | AI 助手「正在思考」气泡 |

---

## 3. 关键决策与理由

### 3.1 eval_legacy 用「强力重皮」，而非重建 DOM

**背景**：要让旧算法页长得和新版一样。
**否定的方案**：按 `eval.html` 的 DOM 从头重写。
**理由**：旧算法 JS（`data.js`/`endLoad.js`/`ajax.js`）**全靠元素 id 操作**，且用了 jQuery **Chosen 插件**（运行时把 `<select>` 包装成 `.chzn-container`）。重建 DOM 要同时保证几十个 id、chosen 初始化、`display:none` 的「自定义」详细行都不出错，风险远大于收益。
**采用方案**：**保留旧 DOM 的控件原文**（用脚本从原文件抽取 select/options/详细行表格），只重排容器 + 注入覆盖 CSS。
**校验手段**：脚本内置自检，比对 45 个关键 id 是否全部在位（`inMotorBrand`/`inMotAdvTr`/`inBattComSNumTd`/`sample` 等），全绿才写回。

### 3.2 合并卡片时必须保留每个部件的图标 id

把「电机+螺旋桨」「电调+电池」合成一张卡时，**特意保留了 4 个图标 id**：`inMotorBrandPic`、`inPropBrandPic`、`inESCBrandPic`、`inBattBrandPic`。
**理由**：旧算法 JS 会在**换品牌时更新这几张图**。若图省事只留一个图标，功能会静默损坏。

### 3.3 英文排版改网格，而不是调宽度

**先算账再动手**：英文 8 个字段挤在 992px 内，**怎么调都不够**——光 `Aerial Photography` 就要约 168px，而 `.fld.wtype` 的 282px 定宽是**按中文最长选项**「整机重量 (机架+动力系统+负载)」定的，英文最长才 `Frame+Load Weight`，白占 100 多 px。
**方案**：英文改 **4 列网格自动分 2 行**（每列约 239px），中文维持 8 列一行不动。
**依赖**：为此在 `<html>` 加 `data-lang` 标记（`langs.js` 的 `applyItemLang` 内，**写在提前 return 之前**，保证首次加载也生效）。
**附带好处**：网格布局下 `.fld` 上的 `flex` 声明自动失效，不用逐条覆盖。

### 3.4 AI 助手「+」按钮简化为标题栏垃圾桶

**问题**：`+` 在聊天输入框旁是「添加附件」的通用语义，实际功能却是清空。
**发现**：它是个「更多功能」展开菜单，而**菜单里只有「清空对话」一项**——为一个选项套一层菜单没必要。
**方案**：菜单和 `+` 全删，改为标题栏（紧邻 ✕）的垃圾桶图标。清空是**对话级**操作，放标题栏比放输入框旁更合语义。

---

## 4. 踩过的坑与根因（最有价值的部分）

### 4.1 布局类

| 现象 | 根因 | 修法 |
|---|---|---|
| 卡片底部一大片空白 | 隐藏的「自定义」详细行仍占一整行 flex **row-gap** | `row-gap:0`，隐藏时高度归零 |
| 机架造型图标重复 | 左侧 `licon` + 下拉 `dl` 自带 `img.flag` | 去掉左侧图标，`dl` 做成选择框外观 |
| 发送键跑到左边 | `.uav-assistant-actions` 是 `space-between`，删掉「+」后只剩箭头 | 改 `flex-end` |
| 助手面板右缘对不齐 | 面板写死 `966px`，内容区是 `1080-48=1032px`，差 66px | 改 `width:100%` 跟随挂载槽 |
| 表头「整机重量(包括负载)」折成三行 | 7% 列宽塞不下 | 改「整机重量 / `<small>`含负载」+ `nowrap` |

> `<small>` **没用 `display:block`**：会和已有的 `<br>` 叠出空行；保持内联让 `<br>` 负责换行，**没加样式的 design_classic 也能正常显示**（浏览器对 `<small>` 默认就缩小字号）。

### 4.2 国际化类

| 现象 | 根因 |
|---|---|
| 英文界面下双击气泡仍是中文 | 气泡由 JS **动态创建**（`$('<div class="mp-tip">双击查看…</div>')`），而 langs.js 的机制是扫 `[id$='Text']` 填充——**动态创建且无 id 的元素天然扫不到** |

> **同类隐患未排查完**：`flyeval_new/js/` 下可能还有别处硬编码中文是这么漏出去的。建议扫一遍。

**修法要点**：改走语言字典 + 在 `applySelectionV2Lang()` 里更新。注意两点：
1. 更新语句要放在函数**提前 return 之前**（否则非 V2 模式下不跟随切换）；
2. 用选择器 `$(".mp-tip")` 而非变量引用（气泡的 `$mpTip` 是 DOM ready 闭包内的局部变量，外部拿不到）。

### 4.3 异步状态类（两次踩同一类坑）

**坑 A：`success` 有提前 return，出错会卡死**
逆向求解的「计算中」状态，恢复必须挂 `complete` 而非 `success`——`success` 里有错误码校验的提前 `return`，只挂它会让按钮永远卡在「求解中」。

**坑 B：助手有两条独立异步路径，只覆盖了一条**
「正在思考」气泡首次实现后**没出现**。线索是状态栏显示「正在根据现有信息补齐候选方案...」而非「正在理解需求...」：

| 输入 | 判定 | 分支 |
|---|---|---|
| 信息完整 | — | `handleParse` → `callAiParse` |
| **信息不全**（如「我想要架FPV」） | `needsClarification()` | **`requestCompletionConfirmation`**（`handleParse` 里**提前 return**） |

两条都是独立的 AI 调用，都要挂气泡。**排查时一度误判为「同步到 wamp 没生效」，实为代码路径遗漏**——教训：先看状态文案指向哪条分支，别先怀疑部署。

### 4.4 CSS 特异性 / 覆盖类

**已知隐患（尚未修）**：`design.html` 的 `.fld.wtype{flex:0 0 282px}` 写在 `@media(max-width:920px)` **之后**，特异性相同、后者胜出——**那个媒体查询里的窄屏规则一直没生效**。

### 4.5 语言字典重复定义（尚未修）

`flyeval_new/js/langData.js` 里 `reTotWeiText` 在**中英两块各定义了两次**，后者覆盖前者，**前一条是死代码**。将来有人改到前面那行会以为没生效。

### 4.6 局域网暴露：403 的真正原因（两个坑叠加）

| 坑 | 说明 |
|---|---|
| **`Require local` 被整个替换** | 换成 `Require ip 192.168.31.0/24` 后，`127.0.0.1` 不属于该网段 → **把自己的 localhost 也一起拒了** |
| **改完没重启 Apache** | Apache 不重读配置，改了等于没改 |

**正确做法**：**保留 `Require local`、再追加**一行网段。Apache 2.4 对多条 `Require` 默认「满足任一即可」（隐式 `RequireAny`），本机和局域网都能访问：

```apache
#   onlineoffline tag - don't remove
    Require local
    Require ip 192.168.31.0/24
```

**排查时的关键判据**：**403 说明 Apache 有响应**（是它自己拒的），和防火墙拦截的**超时**表现完全不同。实测本机防火墙三个配置文件（域/专用/公用）**全部关闭**，所以不需要加放行规则。

> `Require local` 那行上面有 `# onlineoffline tag - don't remove`——它是 **WAMP 托盘「Put Online/Offline」自己管理的**。点那个开关会覆盖手工追加的行。
> 改完需重启：托盘 → Restart All Services，或管理员 PowerShell `Restart-Service wampapache`。

### 4.7 Windows 环境类

| 坑 | 规避方式 |
|---|---|
| 终端 GBK 码页把中文/Emoji 变成 `?` | commit plan **必须写成 UTF-8 文件**再用 `--commit-plan-json <路径>` 传入，**不能**走命令行内联 / here-string / 管道 |
| 路径含中文「叶」经 shell 输出被弄成「Ҷ」 | 用 Python 直接读写文件，**不要**把路径打印出来再复用 |
| 无法重启 Apache（需管理员） | 让用户在托盘操作，或提供提权命令 |

---

## 5. 已知隐患 / 待办清单

| # | 隐患 | 影响 | 优先级 |
|---|---|---|---|
| 1 | `.env`（AI 密钥）不在 git 里 | **上云会静默降级**成本地规则，很难发现 | 🔴 部署必查 |
| 2 | `langData.js` 的 `reTotWeiText` 重复定义 | 改前一条会「不生效」，误导后人 | 🟡 |
| 3 | `.fld.wtype` 媒体查询失效（4.4） | 中文窄屏布局不如预期 | 🟡 |
| 4 | `eval.html` 头部 localStorage 跳转 | 历史上设过 `ui=classic` 的用户访问 eval.html 会被**自动弹到 `eval_classic.html`**（旧皮肤+新算法），绕开新版页 | 🟡 用户已选「暂不动」 |
| 5 | `ee_csv_paths()` 含开发机绝对路径 `C:/Users/reborn/...` | 云上无害（`is_readable` 跳过），但是残留 | 🟢 |
| 6 | JS 动态创建的文案绕过 i18n | 可能还有别处硬编码中文（4.2） | 🟡 待扫 |
| 7 | CSV→DB 合并 | **须先做命名规范化**，否则曲线会悄悄退回估算 | 🟢 见部署指南附.6 |

---

## 6. 环境与操作备忘

### 6.1 部署链路

```
G:\rflysim.com  (git 仓库, 分支 lishuo)
      │  cp / sync_to_wamp.bat(→ sync_to_wamp.ps1, robocopy 增量)
      ▼
c:\wamp\www\rflysim.com  (Apache 实际服务的目录，非 git)
```

**改了 JS 必须 bump 对应 HTML 里的 `?v=`**，否则浏览器用缓存旧 JS。本轮版本号统一为 `20260717_*`。

### 6.2 关键路径

| 项 | 值 |
|---|---|
| 本机局域网 IP | `192.168.31.229`（`以太网` 网卡，`/24`） |
| Apache 配置 | `c:\wamp\bin\apache\apache2.4.9\conf\httpd.conf`（www 目录 `Require` 约 279 行） |
| Apache 备份 | `httpd.conf.bak_beforeLAN_20260717`（本轮改动前） |
| AI 密钥 | `c:\wamp\www\rflysim.com\.env`（**不在 git**，`.gitignore` 已排除——这是对的，别去掉） |
| 服务名 | `wampapache` / `wampmysqld` |

### 6.3 本机特殊情况

- 装有 **Mihomo 代理**（虚拟网卡 `198.18.0.1`）。不影响本机被访问，但**局域网内其他挂了代理的电脑**可能连不上 `192.168.31.229`——需把 `192.168.31.0/24` 加进代理直连/绕过规则。
- 网络位置是 **Public**（公用）。防火墙全关，故不影响；若日后开启防火墙，需注意 Public 配置文件更严格。

### 6.4 提交约定

用本地 `git-auto-commit` skill：`<Emoji> <type>: <中文描述> [Px]`，按功能点分组，每组独立 commit + 日志。

> **分组的现实约束**：同一个文件无法拆到不同 commit。本轮四个改动点共用 `design.html`/`langData.js`，只能按「文件集不重叠」分组，而非纯按功能。
> **脚本输出的小瑕疵**：stderr 打印的哈希是 rebase 前的旧值，**以 `git log` 和 stdout 的 JSON 为准**。

---

## 7. 未提交 / 未纳入版本管理的东西

| 路径 | 说明 |
|---|---|
| `md/flyeval_deployment_update_guide.md` | 部署文档 |
| `md/motor_propeller_market_overview_2026_zh.md` | 市场行情概览 |
| `prototypes/`、`nav-preview.html`、`flyeval-demo.html` | 早期探索原型，同步脚本已排除 |
| `c:\wamp\www\rflysim.com\.env` | **含密钥，永不入库** |
