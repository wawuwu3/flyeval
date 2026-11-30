# 电机网上价格采集

按数据库品牌和完整型号匹配，只忽略 KV。不会改动型号、KV 或动力参数。
保留原币、人民币参考折算、来源地址、抓取时间及网页 SHA256。

## DeepSeek 网页搜索

按用户指定文档 `https://api-docs.deepseek.com/zh-cn/guides/search/`，
`deepseek_motor_search.py` 使用 Bearer 鉴权调用 `/v1/tools/search` 和可选的
`/v1/tools/fetch`，不需要部署或微调模型。配置用户环境变量 `DEEPSEEK_API_KEY`，
或以 `--key-file` 指定仅保存在本机的密钥文件（纯密钥或含该变量的 .env）。
脚本也读取 Windows 用户环境变量，因此配置后不需要重启 Codex。

```powershell
python rflysim.com/tools/deepseek_motor_search.py --plan-only
python rflysim.com/tools/deepseek_motor_search.py --brand T-MOTOR --max-models 3 --count 10
```

首先生成数据库缺价型号去重队列，按型号搜索淘宝、天猫，不按 KV 重复调用。
默认每批最多 3 个型号；历史成功查询不重复发起。默认不调用 Fetch；
可用 `--fetch-limit 3` 为公开网页获取 Markdown，遵守已记录的域名冷却与 robots。
淘宝、天猫商品通过浏览器核实和截图，不用 Fetch 绕过登录。

输出在 `output/motor-price-crawler-20261023/deepseek-search`。
`query-plan.json` 为查询队列，`search-history.json` 为实际搜索结果，
`evidence` 为原始 API 返回值、查询和哈希；不保存 Authorization 头。
搜索摘要和 Markdown 都不自动写价格，核清单只商品、型号、币种后，
仍使用原有备份、原值保护、回读流程写库。此 API 不生成屏幕截图。
鉴权失败或余额不足时停止；只对 408、429、5xx 和网络临时错误有限重试。
文档标价 Search、Fetch 各为每 1000 次有结果的成功请求 5 元。

## 运行

Python 3.10+，安装 `requests`、`beautifulsoup4`。在项目根目录执行：

```powershell
python rflysim.com/tools/motor_price_crawler.py --max-pages 600
python rflysim.com/tools/motor_price_crawler.py --reprocess-only --apply
```

第一条采集并输出候选；第二条将核实候选补入本地数据库。也可采集时直接带 `--apply`。
默认输出 `output/motor-price-crawler-20261023`；重复执行自动续跑。
`--brands Turnigy Hacker` 限定品牌，`--per-host` 限定每站页数。
`--retry-errors` 重试网络错误；站点限流/验证的暂停不会被该参数取消。
`--output` 可指定独立运行目录。不要同时运行两个写同一输出目录的进程。

来源在 `motor_price_sources.json`；可增加公开商家，商家必须有品牌证据。
Shopify 公共目录的币种需先从该店商品页核实后配置 `currency`。
普通网站提取 Product JSON-LD、Product microdata 或商品 OpenGraph 价格。
另外包含 HobbyKing、RCTimer、Dualsky 的商品卡片专用解析器。
网站没有这些结构时需添加专用适配器，不能仅凭页面上某个数字入库。
更新解析器后可用 `--reprocess-only --reparse-cache` 重新解析已有 HTML。
`--seed-catalog` 可导入旧目录里的商品链接，但仍需重新抓取价格证据。

## 数据库

默认本机 MySQL 的 `bdm258386620_db`，root 空密码。可通过环境变量
`RFLYSIM_MYSQL_EXE`、`RFLYSIM_DB_HOST`、`RFLYSIM_DB_USER`、
`RFLYSIM_DB_PASSWORD`、`RFLYSIM_DB_NAME` 覆盖。不读取浏览器密码或 Cookie。

仅补充 `price_cny` 缺失/非正数的记录；已有核实价格不覆盖。
使用表锁、全行旧值保护、写前全表备份、回读逐字段核验，兼容 MyISAM。
每个 `batch-*` 目录保存写入 SQL、回退价格字段 SQL 和证据清单。
回退保留观察历史，不删除 `motor_price_observation`。

## 结果与限制

- `summary.json`、`运行报告.md`：实际采集及入库数量。
- `candidates.json`：型号、报价、货币、来源及汇率日期。
- `remaining-unpriced.json`：仍待补价，不代表全部停售。
- `unavailable-sources.json`：具体网页失败原因。
- `crawl-state.sqlite3`：断点队列和商品观察。
- `evidence/`：原网页/目录响应及 URL、时间、哈希。

版本、绕组、Pro、Antigravity 等差异不消除；不自动采用范围价、配件价、
套装和多只装。缺货商品的公开标价会注明缺货，不保证可成交。
外币采用 Frankfurter 返回日期的参考汇率，不含运费、税费。
遵守 robots.txt；遇到 401/403/429、登录/验证页暂停对应域名。
淘宝动态登录页面不能保证由普通 HTTP 爬虫批量取得，不能用估价补空。

检查匹配保护：

```powershell
python -m unittest discover -s rflysim.com/tools -p test_motor_price_crawler.py
```
