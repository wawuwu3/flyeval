# FlyEval Desktop

## FlyEval 工作台

双击 [FlyEval-Workbench.exe](dist/FlyEval-Workbench.exe)，在同一个窗口切换无人机选型、性能评估和数据库浏览。选型与评估连接本机 FlyEval 服务，通过 Microsoft Edge WebView2 显示。数据库浏览使用内置快照，支持离线查询、分页和 CSV 导出。

工作台使用独立的浏览器配置目录 `%LOCALAPPDATA%\FlyEvalWorkbench\BrowserProfile`。若系统目录不可写，配置和启动日志保存在 EXE 同目录的 `FlyEvalWorkbench-data` 文件夹。

在项目根目录重新打包，`-Python` 指向可用的 Python 3.9+。

```powershell
.\rflysim.com\desktop\build-workbench.ps1 -Python 'C:\path\to\python.exe'
```

使用 `--check` 检查本机服务和内置快照，或使用 `--database` 直接打开数据库标签。

## 数据库浏览器

[`dist/FlyEval-DatabaseViewer.exe`](dist/FlyEval-DatabaseViewer.exe) 是内置数据快照的 Windows x64 桌面程序。双击可查看动力组合、UAVProp-10K 性能曲线、四类部件目录和报价记录。筛选结果可导出为 CSV。

动力组合使用 2026-11-16 冻结快照，性能工作点使用 2026-11-06 清洗导出，部件与报价使用 2026-11-10 数据库导出。页面显示各自日期。价格覆盖按目录记录计数，部件表与选型价格映射表的统计范围各自独立。

源码与构建脚本位于 [`database-viewer/`](database-viewer/)。在项目中使用以下命令重新打包，`-Python` 指向可用的 Python 3.9+。构建需要 .NET Framework C# 编译器。浏览器运行时使用内置快照与 Windows .NET Framework。

```powershell
.\rflysim.com\desktop\database-viewer\build.ps1 -Python 'C:\path\to\python.exe'
```

## 选型启动器

This is a single-EXE launcher for the existing installation on this computer,
not a portable distribution of PHP, MySQL, the database, or the AI model.

Build with `powershell -ExecutionPolicy Bypass -File desktop\build.ps1`.
The output is `FlyEval-无人机选型.exe` on the current user's Desktop.

The launcher checks the local database, starts the existing MySQL and Apache
in hidden user-mode processes if their ports are not already listening, verifies
the selection/evaluation pages and PHP execution, and opens Microsoft Edge in
app mode. No administrator access, service installation, firewall change, data
initialization, database copy, or credential embedding is performed.

Dependencies: Windows x64 with .NET Framework 4.5 or newer, Microsoft Edge,
`C:\wamp\www\rflysim.com`, Apache 2.4.9, MySQL 5.6.17, and PHP 5.5.12 in
their existing WAMP paths. Existing website and database configuration are reused.
AI inference and official product links require Internet access.

The October 9 build opens the updated AI mission-parameter summary and three
recommendations. Transient selection-network failures are retried once. The app
uses the new design page explicitly and bypasses browser proxies for loopback
addresses. Website updates are deployed in the existing WAMP directory; the EXE
does not contain API credentials or copy/overwrite the database.

The app has a dedicated persistent Edge profile at
`%LOCALAPPDATA%\FlyEvalDesktop\BrowserProfile`. Future selection history persists
there; browser-local history from other browsers is not automatically imported.
The backend processes remain available after the window closes to avoid
interrupting other local web users. The launcher never stops existing services.

`FlyEval-无人机选型.exe --check` starts/checks dependencies without opening Edge.
Exit codes: 0 = ready, 1 = failed, 2 = startup already in progress.
Diagnostics: `%LOCALAPPDATA%\FlyEvalDesktop\startup.log`.
