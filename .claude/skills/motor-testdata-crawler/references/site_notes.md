# 站点适配笔记

记录各厂商官网测试数据的交付形态与抓取要点。首次遇到新站点时先 `recon.py` 判形态，
把有效经验回填到本文件，逐步沉淀。

## T-MOTOR

- **uav-cn.tmotor.com / uav-en.tmotor.com（工业动力页）**
  - 老平台产品页的测试数据多为 **HTML 表格**，甚至可"另存为 .xls"（本质是 HTML `<table>`）。
  - `recon.py` 通常判为 `html_table`，落盘 CSV 后直接规范化。
  - 表头典型：型号 / 桨 / 油门 / 电压V / 电流A / 功率W / 转速 / 扭矩N*m / 拉力g / 效率g/W / 温度℃。
- **store.tmotor.com（商城产品页）**
  - 测试数据常以 **图片（数据表截图 + 拉力曲线图）** 放在详情区 → 走 `images` 路径。
  - 部分为 JS 动态加载，`recon.py` 若抓不到图片 URL，需用浏览器渲染后再取图链接（见"动态渲染"）。
- 单位：拉力多为克（g），扭矩 N·m，效率 g/W；电压按测试电压（常 6S≈22–25V / 12S 等）。

## Hobbywing 好盈

- 农业/工业一体动力（XRotor X 系列）产品页与 PDF 规格书为主。
- 测试数据常见于 **PDF 规格书** 或 **图片表格**；网页端 `recon.py` 多判 `images` 或 `manual`。
- 若为 PDF：先下载 PDF，再用 Read 工具按页读表转录（等价于 image_table 流程）。

## 通用经验

- **编码**：国内站点可能 GBK，`recon.py` 已用 `apparent_encoding` 纠偏。
- **反爬**：默认带桌面 UA。若 403，可在脚本 `headers` 里补 `Referer`（同域首页）与 `Accept-Language: zh-CN`。
- **动态渲染（JS 注入）**：`recon.py` 只解析静态 HTML。若页面数据由 JS 异步加载：
  1. 优先找 XHR/接口：浏览器 DevTools → Network → XHR，多为返回测试数据的 JSON 接口，直接 `requests` 拉该接口最干净（归到 `embedded_json` 路径）。
  2. 找不到接口再退回图片路径：用浏览器把图片链接复制出来喂给 `download_images.py --urls-file`。
- **图标 vs 数据图**：`download_images.py --min-bytes 20000` 可过滤掉 logo/图标等小图；数据表/曲线图通常较大（>50KB、宽度>600px）。
