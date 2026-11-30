# FlyEval 新版评估站点 · 部署与更新指南

> 适用范围：`flyeval_new/`（新版多旋翼性能评估页 eval.html / 旧版算法页 eval_legacy.html / 设计页 design.html 等）。
> 两种模式：**A 临时测试（本地电脑作服务）** 与 **B 全量上云（生产）**。
> 更新日期：2026-07-20（新增 B.0.1「上云文件地图」+ B.0.2「让老链接进新版 · 根跳转」）
> 更早：2026-07-17（B 模式重写：补 `.env` 密钥件、本轮新增内容清单、验证清单）

---

## 0. 必读背景：数据是「双来源」

新版评估页的数据来自**两个独立来源**，一致性问题都源于此：

| 数据 | 来源 | 被谁使用 |
|---|---|---|
| 电机**品牌 / 型号 / 螺旋桨 / 电池串数**下拉、动力组合稳态参数 | **MySQL 表** `remodel_uavprop10k_test` | `EnduranceEval.php` 的 `meta/models/props/voltages/esc/calculate` |
| **油门-拉力曲线点**、**品牌实测筛选**的判定依据 | **CSV 文件** `flyeval_new/data/UAVProp-10K.imputed_backup_clean.csv` | `EnduranceEval.php` 的 `thrust_curve` / `estimate_range` / `ee_curve_brand_whitelist` |

**铁律：DB 与 CSV 必须是同一份数据版本。**否则会出现「下拉里有这个型号，但曲线是解析估算 / 品牌被筛掉」的不一致。

> CSV 读取路径由 `ee_csv_paths()` 决定：`dirname(__FILE__)/../data/UAVProp-10K.imputed_backup_clean.csv`——即**谁在跑 PHP，就读谁本地的那份 CSV**。

当前有实测曲线、会出现在下拉里的品牌：**T-MOTOR、SunnySky、Xoar、HobbyWing、KAIYUE**；无实测数据被筛掉的：JFRC、HLY、EMAX、Daulsky、DJI。

---

## 模式 A · 临时测试（本地电脑作服务，暴露局域网）

**目标**：在自己电脑上跑最新版前端，让局域网内其他电脑/手机用浏览器直接访问测试。

### A.1 架构

```
局域网设备 --浏览器--> http://192.168.31.229/rflysim.com/flyeval_new/eval.html
                              │
                     本机 WAMP(Apache+PHP)  ← 服务的是 c:\wamp\www\rflysim.com（不是 G 盘源码）
                              ├── DB：本地 MySQL localhost（推荐） 或 云 MySQL
                              └── CSV：本机 c:\wamp\www\rflysim.com\flyeval_new\data\*.csv
```

> 局域网设备连的是**网页服务(80 端口)**，不是直接连数据库；数据库只有本机 PHP 访问。

### A.2 数据源二选一

| 选项 | DB | 说明 | 建议 |
|---|---|---|---|
| **A1 全本地（推荐）** | 本地 MySQL | 本地库已含全部新数据；与线上**完全隔离**、零风险、无公网延迟 | ✅ 纯测试新版效果就用这个 |
| A2 本地 web + 云 DB | 云 `DB_HOST` | 顺带验证云库增量更新 | ⚠️ 新数据会**即时出现在线上老站点**（共享同一个库）；每次查询走公网有延迟 |

- A1：`flyeval_new/php/mysql.class.php` 保持 `$host='localhost'`，不用改。
- A2：把 `$host` 改为 `DB_HOST` + 云凭据（见配置文件），前提是云库允许远程连（西数 my3w.com 支持）。

### A.3 暴露到局域网（步骤）

1. **同步最新代码到 www**（WAMP 服务的是 www，不是 G 盘）：
   - `Copy-Item` 需要的文件，或运行 `sync_to_wamp.ps1`（robocopy 封装，只增量复制）。
   - 若改了 JS，**务必 bump** `eval.html` / `eval_classic.html` 里的 `?v=` 版本号，否则浏览器用缓存旧 JS。
2. **Apache 放开访问**：`c:\wamp\bin\apache\apache2.4.9\conf\httpd.conf` 中 www 目录块（约第 279 行）：
   ```apache
   # 原：Require local
   Require ip 192.168.31.0/24    # 只放行本局域网，比 Require all granted 安全
   ```
   `Listen 0.0.0.0:80` 已就绪，不用改。改完重启 Apache。
3. **Windows 防火墙**：放行入站 TCP **80**（给 `httpd.exe` 或端口 80 建入站规则）。
4. **访问地址**（本机 IP=`192.168.31.229`，以 `ipconfig` 实测为准）：
   ```
   http://192.168.31.229/rflysim.com/flyeval_new/eval.html
   ```
   其他设备需与本机**同一子网** `192.168.31.x`。
5. ⚠️ 本机若装了 **Mihomo/Clash 代理**（虚拟网卡 198.18.0.1），可能拦局域网回包——把 `192.168.31.0/24` 加进代理的**直连/绕过**规则。

### A.4 测试结束

改回 `Require local`（或关闭防火墙规则）即可收回局域网访问。

---

## 模式 B · 全量上云（生产，不再走本地服务）

**目标**：把最新的代码 + 数据 + CSV + 密钥全部对齐到云服务器，云站点直接对外。

### B.0 动手前先认清现状

- **云上现在跑的是老站点**（`flyeval.com` 那套：`index.html` + `js/ajax.js` → `php/CalcReqData.php`）。
- **`master` 分支 ≈ 老站点**；新版全部内容在 **`lishuo`** 分支上。两者差距很大：

  ```bash
  git log master..lishuo --oneline   # 约 50 个提交
  git diff master..lishuo --stat     # 约 463 个文件
  ```

- 所以这不是「小增量」，而是**把 `flyeval_new/` 整个子站首次搬上云**。老站点根目录的文件（`index.html`、`recalc.html` 等）**不要动**，两者可以共存：新站在 `/flyeval_new/` 子目录下。

> ⚠️ 仓库里那个 630MB 的 `数据库文件/备份/.../sql/bdm258386620_db.sql` 是**全库快照，仅作归档**，**绝不要**传到云上或导入云库。上云只用 `数据库文件/导入/` 下的增量 SQL。

### B.0.1 上云文件地图（动手前先看这张，别传错打挂线上）

> **最常见的误解**：以为「把仓库根目录的 `html/css/js` 替换到云上」。**方向反了**——根目录那些是**老站点**（线上 `flyeval.com` 正在跑）的文件，覆盖它们会直接波及线上。
> **上云只搬 `flyeval_new/` 子站 + `paper/index.html`，根目录一律不碰。**

| | 内容 | 说明 |
|---|---|---|
| ✅ **要传** | `flyeval_new/` 整目录 | 新版主体、自包含。按 B.2③ 排除清单 |
| ✅ **要传** | `paper/index.html` | 本轮加了悬浮提示；在仓库根、不在 `flyeval_new/` 下，**最易漏** |
| ❌ **不动** | 根目录 `index.html`、`js/`、`css/`、`php/`、`recalc.html`、`recalc_assistant.html` | 老站点在用，动了波及线上 |
| ❌ **不动** | 根目录 `index_v2.html`、`php/*_v2.php`、`php/SelectionV2*.php`、`js/*_v2.js`、`js/uav-assistant-widget.js`、`css/uav-assistant-widget.css` | **早期 V2**，已被 `flyeval_new/` 取代（见下） |
| ❌ **不传** | `数据库文件/备份/`、`docs/`、`.claude/`、`.data/`、`prototypes/`、`sync_to_wamp.*` | 归档 / 文档 / 日志 / 本地部署脚本 |

**⚠️ 根目录有一套「早期 V2」，别被它迷惑**

`git diff master..lishuo` 会看到根目录也改了 `index_v2.html`、`php/CalcReqData_v2.php`、`php/ReCalcReq_v2.php`、`php/SelectionV2AiParse.php`、`js/data_v2.js`、`js/uav-assistant-widget.js` 等——这些是 V2 **最早直接在根目录做的版本**（commit `8bb6530`「新增 FlyEval 正向 V2 页面」、`24a1518`「接入 V2 AI 选型助手后端」等），后来整个重构进独立的 `flyeval_new/` 子站。**它们是历史遗留，本次上云不传。**

> **判据**：新版一切以 `flyeval_new/` 为准；根目录同名 / 近名文件，要么属老站点、要么是被取代的早期 V2，**都不在上云范围**。这与 §1.3「新旧站是两套独立文件」一致（见开发上下文与决策记录）。

**两条独立通道，别混为一谈**

| 通道 | 传什么 | 用什么凭据 |
|---|---|---|
| **DB** | 3 个增量 SQL（KAIYUE、T-MOTOR Hobby、T-MOTOR 专业线）| 云 MySQL 账号（在 `master` 的 `php/mysql.class.php` 内：`DB_HOST`）|
| **FTP** | CSV、`flyeval_new/`、`paper/index.html`、云端 `.env` | **FTP 账号（另给，不等于 DB 账号）** |

> **只有 DB 账号传不了文件；只走 FTP 加不了新电机数据。两条都要走。**
> 本机**无 mysql 客户端**：DB 那步要么在 phpMyAdmin 里跑 SQL，要么授权远程连 `my3w.com`（需先把执行机公网 IP 加进西数远程白名单）。

### B.0.2 让「老链接」直接进新版（根跳转方案）

> **需求**：希望用**之前的 `flyeval.com` 首页链接**就能进最新系统，而不是让用户记新地址 `/flyeval_new/eval.html`。
> **选定方案**：**根跳转**（改动最小、风险最低；代价是地址栏最终会显示 `/flyeval_new/eval.html`）。其余方案（新版占根目录 / rewrite 保持 URL 不变）见下方「方案对比」。

**⚠️ 关键：根 `index.html` 是「双角色」文件，不能整体替换**

它的 `<head>` 里内置了域名跳转逻辑：

| 访问域名 | 现有行为 |
|---|---|
| `rflysim.com` / `rflysim.cn` | 跳文档站 `/doc/zh/` 或 `/doc/en/` |
| `flyeval.com`（及本地 IP） | 不跳转，渲染 flyeval 评估**老首页** |

所以**只能在「非 rflysim 域名」那条路径上追加一句跳转**，保留 `/doc/` 逻辑不动，否则会把 `rflysim.com` 主站也误导到评估页。

**改法**（在 `index.html` 现有跳转脚本**末尾追加**）：

```js
// flyeval.com / 本地访问：进入新版评估系统（保留上面 rflysim.com→/doc/ 的逻辑不动）
if (location.href.indexOf("rflysim.com") === -1 &&
    location.href.indexOf("rflysim.cn")  === -1) {
    location.replace("flyeval_new/eval.html");  // 直接指终点：flyeval_new/index.html 自身也会再跳 eval.html
}
```

- 用 `location.replace` 而非 `href`：**不留浏览器历史**，用户点「后退」不会卡在跳转页。
- 目标直接写 `flyeval_new/eval.html`，避免经 `flyeval_new/index.html` 二次跳转。

**保留老首页（回滚 / 对比用）**：把改动前的 `index.html` 另存一份 `index_legacy.html`（**不含**上面这段），老首页仍可经 `flyeval.com/index_legacy.html` 访问。

> **这是唯一一个「有意改动的老站根文件」**，是 B.0.1「根目录一律不动」的**明确例外**。改前务必**备份云端原 `index.html`**（并入 B.4 第 1 步一起备份）。

**并入 B.4 上线顺序**：`flyeval_new/` 前端部署完之后，再上传①改好的根 `index.html` ②另存的 `index_legacy.html`。
**验证**：`flyeval.com/` → 自动进新版 `eval.html`；`rflysim.com/` → 仍进 `/doc/`（确认没被误伤）；`flyeval.com/index_legacy.html` → 仍是老首页。

### B.1 架构

```
外部用户 --浏览器--> 云 Web 服务器（rflysim.com）
                         ├── flyeval_new/ 前端 + PHP（FTP 部署）
                         ├── DB：云 MySQL DB_HOST（Web 与 MySQL 分离主机）
                         ├── CSV：云端 flyeval_new/data/*.csv（FTP 上传）
                         ├── .env：AI 密钥（git 带不走，必须手工建）
                         └── 外网出站：PHP → api.deepseek.com（AI 选型助手依赖）
```

### B.2 更新「五件套」一起对齐

> 旧版指南写的是「四件套」，**漏了 ⑤ `.env`**——它被 `.gitignore` 排除，git 和 FTP 同步都带不走，
> 漏了不会报错，只会让 AI 选型助手**静默降级成本地规则**，很难发现。

**① DB 增量（现有表内 INSERT，不新建库）**
- **为什么不单独建库/建表**：西数共享主机一般只给一个库 `bdm258386620_db`（多半建不了新库）；且 `EnduranceEval.php` 是**单表逻辑**，新表就要把所有查询改成 UNION，得不偿失；新数据 schema 与现有表**完全一致（17 列）**，天然适合合并。
- **范围隔离原则**：增量脚本只清理其负责的品牌或精确型号后再 `INSERT`。其中 Hobby 脚本仅迁移 7 个已确认型号，从 `T-MOTOR` 拆分到 `T-MOTOR HOBBY`，不会用 `F%` 等宽泛条件影响其他型号。
- **可用现成 SQL**：`数据库文件/导入/kaiyue_remodel.sql`、`tmotor_hobby_remodel.sql`、`tmotor_store_new_remodel.sql`。它们是「品牌/型号范围内 DELETE + INSERT」的幂等脚本，只影响我们新增的那几类，对原始 UAVProp 数据零触碰。
  - 已有数据库只需拆分品牌时，优先执行 `tmotor_hobby_brand_migration.sql`；它用单条精确 `UPDATE` 迁移 7 个型号并附带核对查询，适合不支持事务的 MyISAM 表。
  - 更保守可把 `DELETE` 行删掉只留 `INSERT`——但该表**无主键/唯一索引**，须先确认云端不存在这些品牌再跑，避免重复行。

**② CSV 上传**
- **只需要一个文件**：`UAVProp-10K.imputed_backup_clean.csv`（2.2MB）→ 云端 `flyeval_new/data/`。
- `data/` 本地有 106MB，但**绝大多数是 `*.backup_*` 快照和爬虫原始数据集，一个都不用传**。PHP 只读上面这一个 CSV。
- 漏传 = 云上曲线全部回退「解析估算」、品牌实测筛选失准。

**③ 前端 + PHP 部署**
- `flyeval_new/` → 云 Web 根下的同名目录（FTP）。
- **排除清单**（直接沿用 `sync_to_wamp.ps1` 的口径）：
  - 目录：`.git`、`.data`、`logreport`、`prototypes`
  - 文件：`.env`、`.env.backup_*`、`*.backup_*`、`Thumbs.db`、`sync_to_wamp.*`、`nav-preview.html`、`flyeval-demo.html`
- **`logreport/` 要在云端手工建**并给写权限——它被排除在同步之外，但程序要往里写日志。
- 传完确认 `images/`(42M) 与 `js/`(15M) 完整，缺图会大面积开天窗。

**④ 配置改 host**
- 云端 `flyeval_new/php/mysql.class.php` 的 `$host` 改为 `DB_HOST`（云上 Web 与 MySQL 是分离主机，**即使在云服务器上也要用这个域名，不能用 localhost**；凭据见配置文件）。

**⑤ `.env`（AI 选型助手密钥）← 最容易漏**
- **本地现状**：只存在于 `c:\wamp\www\rflysim.com\.env`，**不在 git 仓库里**（`.gitignore` 第 1-3 行已排除，这是对的，别去掉）。
- **读取位置**（`SelectionV2AiParse.php` 依次加载，任一即可）：
  ```
  <站点根>/.env          ← 本地用的是这个
  <站点根>/flyeval_new/.env
  ```
- **要在云端手工新建**，内容参照本地那份，但**有两项必须改**：

  | 变量 | 本地值 | 上云怎么办 |
  |---|---|---|
  | `DEEPSEEK_API_KEY` | （见本地 .env） | 原样照抄 |
  | `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | 原样照抄 |
  | `DEEPSEEK_MODEL` | `deepseek-v4-flash` | 原样照抄 |
  | `AI_CA_BUNDLE` | `C:\wamp\www\rflysim.com\certs\cacert.pem` | ❌ **删掉这行**——Windows 绝对路径，云上（Linux）不存在，留着会导致 curl 报错 |
  | `AI_VERIFY_SSL` | `true` | 原样照抄；**绝不要**为了「先跑通」改成 false |

- **权限**：`.env` 含密钥，确认 Web 不可直接下载（放站点根且服务器不解析 `.env`；稳妥起见可在 `.htaccess` 里 `Require all denied`）。
- **出站限制**：西数共享主机**可能禁止 PHP 对外发起 HTTPS 请求**。若助手一直走本地规则，先验证出站是否通（见 B.4 第 5 条）。

### B.3 本次要上的新内容（07-15 之后新增，指南上一版没覆盖）

```bash
git log --oneline -6 lishuo    # 本轮内容
```

| 提交 | 内容 | 涉及文件 |
|---|---|---|
| `5f31864` | **新增旧版算法页** `eval_legacy.html` | 新文件 + `langData.js` |
| `52a6557` | 首页入口「经典版界面」→「旧版算法」，三档算法说明 | `eval.html`、`eval_classic.html`、`endurance-eval.js`、`paper/index.html` |
| `11cb36c` | `<html>` 加 `data-lang` 语言标记 | `langs.js` + 两个评估页 |
| `338ef6f` | AI 助手文案正式化、清空按钮、面板对齐 | `uav-assistant-widget.js/.css` |
| `8c3cbf9` | 求解中提示、表头、英文排版、气泡国际化 | `design.html`、`design_classic.html`、`ajaxReCalc.js`、`langData.js` |
| `19f0d9e` | AI 助手「正在思考」气泡 | `uav-assistant-widget.js/.css` + 两个设计页 |

**注意点**：

- **`eval_legacy.html` 用的是旧算法**（`js/data.js` + `js/ajax.js` → `php/CalcReqData.php`），**不查 `remodel_uavprop10k_test`**。已核实它依赖的 30 个资源（`data.js`/`chosen.jquery.js`/`css/style.css` 等）**全部在 `flyeval_new/` 内自包含**，整目录传上去即可，不依赖老站点根目录。
- **`paper/index.html` 在仓库根、不在 `flyeval_new/` 下**，本轮它也改了（加了悬浮提示），别漏传。
- 本轮 JS 改动多，`?v=` 版本号都已 bump（`20260717_*`）。**FTP 覆盖时别只传 JS 不传 HTML**，否则版本号还是旧的，浏览器继续用缓存。

### B.4 上线顺序

1. **先备份**（回滚保险）
   - 云端导出 `remodel_uavprop10k_test`（phpMyAdmin 导出 / `mysqldump`）。
   - 云端 Web 目录打包备份一份（至少备份要覆盖的文件）。
2. **DB 增量 INSERT**：跑 `kaiyue_remodel.sql`、`tmotor_hobby_remodel.sql`、`tmotor_store_new_remodel.sql`。
   - 跑完核对行数：`SELECT MotorBrand, COUNT(*) FROM remodel_uavprop10k_test GROUP BY MotorBrand;`
3. **上传 CSV**：`UAVProp-10K.imputed_backup_clean.csv` → 云端 `flyeval_new/data/`。
4. **FTP 部署** `flyeval_new/`（按 B.2③ 排除清单）+ 根目录的 `paper/index.html`。
5. **改 `mysql.class.php` 的 `$host`** + **手工建 `.env`**（按 B.2⑤ 的表，记得删 `AI_CA_BUNDLE`）。
6. **建 `logreport/` 并给写权限**。
7. **逐项验证**（见 B.5）。

### B.5 验证清单（逐条打勾，别只看首页能开）

| # | 验证项 | 预期 | 不对说明 |
|---|---|---|---|
| 1 | 打开 `/flyeval_new/eval.html` | 页面正常、导航正常 | 静态资源没传全 |
| 2 | 电机品牌下拉 | **只有 5 个**：T-MOTOR / SunnySky / Xoar / HobbyWing / KAIYUE | CSV 没传或路径不对 |
| 3 | 选完动力系统 | 曲线来源显示「**实测插值**」而非「解析估算」 | CSV 没传 |
| 4 | 整机重量 | 选完动力系统后**自动填**推荐值 | 后端 `EnduranceEval.php` 没更新 |
| 5 | 设计页 → AI 选型 → 输入「载重2kg，续航20分钟」 | 出「正在思考」气泡 → 参数被填入 | 若助手回「AI 解析暂不可用，已用本地规则」= **`.env` 没配 或 出站被封**（关键项） |
| 6 | 设计页 → 逆向求解 | 按钮转圈 → 出推荐配置表 | JS 版本号缓存 / DB 增量没跑 |
| 7 | 首页 → 「旧版算法」按钮 | 进 `eval_legacy.html`，能选品牌并算出结果 | `data.js`/`ajax.js`/`CalcReqData.php` 没传 |
| 8 | 切 English | 无中文残留、设计页需求区排 2 行 | `langs.js`/`langData.js` 版本号旧 |
| 9 | 老站点 `flyeval.com` 首页 | **仍正常**（没被新站波及） | 误覆盖了根目录文件 |

### B.6 回滚预案

- **前端**：用第 1 步的备份覆盖回去（`flyeval_new/` 整目录删掉也行，老站点不依赖它）。
- **DB**：按品牌/型号删掉新增行（新数据都是独立品牌，不碰原始 UAVProp 数据）：

```sql
DELETE FROM remodel_uavprop10k_test WHERE MotorBrand='KAIYUE';
DELETE FROM remodel_uavprop10k_test WHERE MotorBrand='T-MOTOR'
  AND (MotorModel LIKE 'F1204%' OR MotorModel LIKE 'F100 %' OR MotorModel LIKE 'F2004%'
       OR MotorModel LIKE 'F50 %' OR MotorModel LIKE 'F30 %' /* + 专业线型号范围 */);
```

- **最坏情况**：恢复第 1 步导出的整表备份。
- **`.env`**：密钥泄露风险时，去 DeepSeek 控制台**吊销并换发**，改 `.env` 即可，不用重新部署代码。

---

## 附 · CSV 与 DB 的分工，以及「把 CSV 并进 DB」的可行性

> 常见疑问：CSV 是不是只为了画曲线？能不能干脆并进 DB，省掉「两份数据要同版本」这条铁律？
> 结论：**值得做，但它是数据治理任务，不是「导个表」的活**。下面是分析依据。

### 附.1 CSV 不只画曲线——它还决定品牌能不能出现

`EnduranceEval.php` 里 CSV 一共喂三处：

| 用途 | 代码入口 | 漏传的后果 |
|---|---|---|
| **品牌下拉筛选** | `meta` → `ee_curve_brand_whitelist()` → `ee_curve_model_keys()` | **最严重**：决定品牌**能不能出现在下拉里** |
| 油门-拉力曲线 | `thrust_curve` | 曲线退回「解析估算」 |
| 预计拉力范围 / 整机重量推荐 | `estimate_range`、`thrust_range` | 推荐值不准 |

即「**CSV 是「哪些品牌算有实测数据」的判定依据**」，不只是绘图数据源。这正是「DB 与 CSV 必须同版本」的由来：

- **DB (`remodel_uavprop10k_test`)** → 下拉选项、稳态参数、`calculate` 算力
- **CSV** → 品牌准入判定 + 曲线点 + 拉力范围

### 附.2 服务器端读 CSV 不是性能问题（也不该为性能而迁 DB）

- **相对路径排第一**：`ee_csv_paths()` 首选 `dirname(__FILE__)/../data/...`，Linux 正常命中；第二个候选 `C:/Users/reborn/...` 是开发机残留，云上 `is_readable` 失败即跳过，无害（可择机清理）。
- **流式读取**：用 `fopen` + `fgetcsv` **逐行**读，不是一次性吞内存，2.2MB 的内存开销可忽略。
- **本地磁盘 vs 公网**：CSV 在 Web 服务器**本地**；而 DB 在 `DB_HOST`——**是另一台主机，每次查询走公网**。所以读本地 CSV 往往**比查云 DB 更快**。
- 早期实测 `meta` 扫全 CSV 约 415ms，已通过**静态品牌白/黑名单**规避（只有遇到名单外的新品牌才真去扫 CSV）。

> 若云主机开了 `open_basedir`，确认 `flyeval_new/data/` 在允许范围内即可（它在站点目录内，通常没问题）。

### 附.3 数据量不是障碍，粒度不同而已

| 项 | 值 |
|---|---|
| CSV 行数 | **11,094** 个测试点 |
| 唯一组合（型号+桨+串数） | **781** |
| 平均每条曲线 | **14.2** 个点 |

1 万行对 MySQL 毫无压力。但粒度不同——DB 是「每组合一行」的建模参数，CSV 是「每组合约 14 行」的原始测点——所以**不能塞进 `remodel_uavprop10k_test`，须新建一张曲线点表**（同库建表是允许的，不同于「建新库」）。

### 附.4 真正的坑：匹配是「双向模糊子串」，SQL 干不了

曲线检索的核心（`ee_curve_rows_for` 内）：

```php
$csv_model_key = ee_norm_key($cols[0]);   // 转小写 + 删掉 空格 - _ / \ * x ×
// 双向子串匹配：谁包含谁都算命中
if (strpos($csv_model_key, $model_key) === false
 && strpos($csv_model_key, $brand_model_key) === false) continue;
if (strpos($csv_prop_key, $prop_key) === false
 && strpos($prop_key, $csv_prop_key) === false) continue;
```

**这不是相等比较，而是「A 含 B 或 B 含 A」**。为什么这么写？因为 **DB 与 CSV 的型号命名对不上**（`T-MOTOR G30X10.5` / `G30*10.5` / `G30 10.5` 之类），`ee_norm_key()` 先抹掉分隔符再模糊匹配，是在**硬扛命名不一致**。

搬到 SQL 会立刻失效：

```sql
WHERE (csv_key LIKE CONCAT('%', ?, '%')     -- 前导通配符 → 索引失效，全表扫
    OR ? LIKE CONCAT('%', csv_key, '%'))    -- 反向匹配 → 根本无法建索引
```

只剩两条路，**都不好**：

| 方案 | 后果 |
|---|---|
| 保留模糊匹配 | 每次查曲线全表扫 11k 行，**还要走公网** → 大概率比现在读本地 CSV 更慢 |
| 改成精确匹配 | 靠模糊匹配兜住的命名不一致会**匹配不上**，曲线大面积退回「解析估算」 |

### 附.5 分开看，两个用途结论相反

- **品牌白名单判定 → 搬进 DB 划算**：换成 `SELECT DISTINCT` 走索引，又快又干净，还能去掉写死的静态白名单。
- **曲线点检索 → 搬进 DB 更糟**，除非先解决命名匹配。

### 附.6 真要做的话，正确顺序

1. **先做命名规范化**：给 DB 与曲线表都存一列统一的 `norm_key`，把双向模糊匹配变成**精确匹配 + 索引**。
2. 上一步完成后，才谈得上建曲线点表、迁数据、把 `ee_curve_rows_for()` 改走 SQL。
3. 收益：**消灭「DB 与 CSV 必须同版本」这条铁律**（部署少一件套、少一类事故），品牌判定也变快。

> ⚠️ **不要跳过第 1 步直接迁**。否则是把「部署时容易漏文件」（明显、好查）换成「线上曲线悄悄退回估算」（隐蔽、难发现），后者更糟。
> 动手前建议先统计：当前 DB 型号名与 CSV 型号名**到底有多少对不上、靠模糊匹配兜住**——这个数决定第 1 步的成本。

---

## 通用注意事项

1. **DB 与 CSV 同版本**：任何模式下都要对齐，否则下拉与曲线/筛选对不上。
2. **共享库 = 影响线上**：云 `bdm258386620_db` 是线上老站点共用的同一个库；一旦写入，线上立刻可见。测试期想隔离就用**本地库**（模式 A1）。
3. **无主键防重复**：`remodel_uavprop10k_test` 无主键，纯 INSERT 脚本只能「确认不存在 → 跑一次」，否则产生重复行；用带范围 DELETE 的幂等脚本则可重复跑。
4. **安全**：
   - 生产库凭据硬编码在 master 的 `php/mysql.class.php`；建议后续收敛到环境变量 / 独立配置，别进公开可读目录。
   - 局域网暴露仅限**可信内网**；**绝不要**把 80 / 3306 映射到公网。
5. **JS 缓存**：改了 JS 一定要 bump `eval.html` / `eval_classic.html` 的 `?v=` 版本号，否则浏览器不重载。

---

## 附录 · 关键路径 / 参数速查

| 项 | 值 |
|---|---|
| 本机局域网 IP | `192.168.31.229`（`ipconfig` 实测为准） |
| 局域网访问 URL | `http://192.168.31.229/rflysim.com/flyeval_new/eval.html` |
| WAMP 站点根 | `c:\wamp\www\rflysim.com`（Apache DocumentRoot=`c:/wamp/www/`） |
| Apache 配置 | `c:\wamp\bin\apache\apache2.4.9\conf\httpd.conf`（www 目录 `Require` 约第 279 行；`Listen 0.0.0.0:80`） |
| 本地 DB 配置 | `flyeval_new/php/mysql.class.php` → `localhost / root / 空密码 / bdm258386620_db` |
| 云 DB 配置 | 老站点 `php/mysql.class.php` → `DB_HOST / bdm258386620 / <见文件> / bdm258386620_db` |
| 主数据表 | `remodel_uavprop10k_test` |
| 曲线/筛选 CSV | `flyeval_new/data/UAVProp-10K.imputed_backup_clean.csv`（**上云只需这一个**，2.2MB） |
| 增量 SQL | `数据库文件/导入/{kaiyue,tmotor_hobby,tmotor_store_new}_remodel.sql` |
| **AI 密钥文件** | 本地 `c:\wamp\www\rflysim.com\.env`（**不在 git 里**）；云端需手工建于站点根或 `flyeval_new/` 下 |
| AI 解析接口 | `flyeval_new/php/SelectionV2AiParse.php` → `api.deepseek.com`（需 PHP 出站 HTTPS） |
| 旧算法接口 | `flyeval_new/php/CalcReqData.php`（`eval_legacy.html` 用，不查 remodel 表） |
| 同步脚本 | `sync_to_wamp.ps1`（robocopy 增量；排除目录 `.git/.data/logreport/prototypes`，排除文件 `.env`/`*.backup_*`/`nav-preview.html`/`flyeval-demo.html` 等） |
| 有实测曲线的品牌 | T-MOTOR、SunnySky、Xoar、HobbyWing、KAIYUE |
| 目录体积 | `flyeval_new/` 共 162M：`data/`106M（**多为 backup，几乎不用传**）、`images/`42M、`js/`15M |
| 不要上云的东西 | `数据库文件/备份/.../sql/bdm258386620_db.sql`（630MB 全库快照，仅归档） |
