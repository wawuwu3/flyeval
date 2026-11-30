# FlyEval - 局域网访问开关
#
# 作用：在 httpd.conf 的 www 目录块里增删「Require ip <本机网段>」，并重启 Apache 生效。
#   开启 = Require local + Require ip 192.168.x.0/24   → 本机和局域网都能访问
#   关闭 = Require local                               → 只有本机能访问
#
# 用法：
#   双击 toggle_lan_access.bat          （推荐，会自动提权）
#   或： .\toggle_lan_access.ps1 -Action status   查看当前状态（无需管理员）
#        .\toggle_lan_access.ps1 -Action on/off/toggle
#
# 注意：
#   1. 必须保留 Require local。若只留网段，127.0.0.1 不属于该网段，本机会被一起拒绝（403）。
#      Apache 2.4 对多条 Require 默认「满足任一即可」（隐式 RequireAny），所以两条并存即可。
#   2. 改完必须重启 Apache，否则配置不重读，等于没改。
#   3. Require local 上方的「onlineoffline tag」是 WAMP 托盘「Put Online/Offline」管理的，
#      点那个开关会覆盖掉本脚本追加的网段行；届时重跑本脚本即可。

param(
    [string]$Conf    = "C:\wamp\bin\apache\apache2.4.9\conf\httpd.conf",
    [string]$Httpd   = "C:\wamp\bin\apache\apache2.4.9\bin\httpd.exe",
    [string]$Service = "wampapache",
    [ValidateSet("toggle", "on", "off", "status")]
    [string]$Action  = "toggle"
)

$ErrorActionPreference = "Stop"
$marker = "#   onlineoffline tag - don't remove"

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $pr = New-Object Security.Principal.WindowsPrincipal($id)
    return $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-LanSubnet {
    # 只挑真实局域网网卡：排除回环、APIPA(169.254)、以及 Mihomo/Clash 类代理虚拟网卡(198.18)
    $all = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
        $_.IPAddress -notlike "127.*" -and
        $_.IPAddress -notlike "169.254.*" -and
        $_.IPAddress -notlike "198.18.*"
    }
    $lan = $all | Where-Object {
        $_.IPAddress -like "192.168.*" -or
        $_.IPAddress -like "10.*" -or
        $_.IPAddress -match "^172\.(1[6-9]|2[0-9]|3[01])\."
    } | Select-Object -First 1
    if ($null -eq $lan) { return $null }
    $o = $lan.IPAddress -split '\.'
    return [pscustomobject]@{
        Ip     = $lan.IPAddress
        Subnet = "$($o[0]).$($o[1]).$($o[2]).0/$($lan.PrefixLength)"
        Alias  = $lan.InterfaceAlias
    }
}

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "  FlyEval  局域网访问开关" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

if (-not (Test-Path $Conf)) { throw "找不到 Apache 配置：$Conf" }

# ---- 1) 解析当前状态 ----
$text = [System.IO.File]::ReadAllText($Conf)
$rx = [regex]("(?m)" + [regex]::Escape($marker) + "\r?\n[ \t]*Require local[ \t]*\r?\n(?<extra>(?:[ \t]*Require ip[^\r\n]*\r?\n)*)")
$m = $rx.Match($text)
if (-not $m.Success) {
    throw "httpd.conf 里没找到 onlineoffline 标记块（可能被 WAMP 托盘改过结构）。请人工检查第 279 行附近。"
}
$currentOn = $m.Groups["extra"].Value.Trim().Length -gt 0
$currentDesc = "仅本机 (Require local)"
if ($currentOn) { $currentDesc = "局域网已开启 -> " + $m.Groups["extra"].Value.Trim() }

Write-Host ""
Write-Host "  当前状态：$currentDesc"

$lan = Get-LanSubnet
if ($null -ne $lan) {
    Write-Host "  本机网卡：$($lan.Alias)  IP=$($lan.Ip)  网段=$($lan.Subnet)"
} else {
    Write-Host "  本机网卡：未检测到局域网 IPv4" -ForegroundColor Yellow
}

# ---- 2) 只看状态就退出 ----
if ($Action -eq "status") {
    Write-Host ""
    if ($currentOn) {
        $svc = Get-Service $Service -ErrorAction SilentlyContinue
        $st = "未知"
        if ($null -ne $svc) { $st = $svc.Status }
        Write-Host "  Apache 服务：$st"
        if ($null -ne $lan) {
            Write-Host "  访问地址：http://$($lan.Ip)/rflysim.com/flyeval_new/design.html" -ForegroundColor Green
        }
    }
    exit 0
}

# ---- 3) 决定目标状态 ----
$targetOn = -not $currentOn
if ($Action -eq "on")  { $targetOn = $true }
if ($Action -eq "off") { $targetOn = $false }

if ($targetOn -eq $currentOn) {
    Write-Host ""
    Write-Host "[跳过] 已经是目标状态，无需改动。" -ForegroundColor Yellow
    exit 0
}

if ($targetOn -and ($null -eq $lan)) {
    throw "检测不到局域网 IPv4，无法确定放行网段。请先接入局域网。"
}

if (-not (Test-Admin)) {
    Write-Host ""
    Write-Host "[错误] 重启 Apache 需要管理员权限。" -ForegroundColor Red
    Write-Host "       请改用双击 toggle_lan_access.bat（会自动提权）。" -ForegroundColor Red
    exit 1
}

# ---- 4) 备份 + 改写 ----
$stamp  = Get-Date -Format "yyyyMMdd_HHmmss"
$backup = "$Conf.bak_lan_$stamp"
Copy-Item $Conf $backup
Write-Host ""
Write-Host "[1/3] 已备份 -> $backup"

# 始终保留 Require local；开启时在其后追加网段行
$repl = "$marker`r`n    Require local`r`n"
if ($targetOn) {
    $repl = "$marker`r`n    Require local`r`n    Require ip $($lan.Subnet)`r`n"
}
# 用下标拼接而非 regex Replace，避免替换串里的 $ 被当成分组引用
$new = $text.Substring(0, $m.Index) + $repl + $text.Substring($m.Index + $m.Length)

# httpd.conf 为纯 ASCII，用无 BOM 写回（带 BOM 会让 Apache 解析首行出错）
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($Conf, $new, $utf8NoBom)

# ---- 5) 语法检查（错了立刻回滚，不要留坏配置） ----
$tmpO = [System.IO.Path]::GetTempFileName()
$tmpE = [System.IO.Path]::GetTempFileName()
$p = Start-Process -FilePath $Httpd -ArgumentList "-t" -NoNewWindow -Wait -PassThru `
                   -RedirectStandardOutput $tmpO -RedirectStandardError $tmpE
$check = ((Get-Content $tmpE -Raw) + (Get-Content $tmpO -Raw)).Trim()
Remove-Item $tmpO, $tmpE -Force -ErrorAction SilentlyContinue

if ($p.ExitCode -ne 0) {
    Copy-Item $backup $Conf -Force
    Write-Host "[2/3] 语法检查失败，已回滚：" -ForegroundColor Red
    Write-Host $check -ForegroundColor Red
    exit 1
}
Write-Host "[2/3] 语法检查通过：$check" -ForegroundColor Green

# ---- 6) 重启 Apache（不重启配置不生效） ----
try {
    Restart-Service $Service -ErrorAction Stop
    Write-Host "[3/3] Apache 已重启（$Service）" -ForegroundColor Green
} catch {
    Write-Host "[3/3] Apache 重启失败：$($_.Exception.Message)" -ForegroundColor Red
    Write-Host "       请用 WAMP 托盘 -> Restart All Services 手动重启。" -ForegroundColor Yellow
    exit 1
}

# ---- 7) 结果 ----
Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
if ($targetOn) {
    Write-Host "  局域网访问：已开启" -ForegroundColor Green
    Write-Host "  放行网段：$($lan.Subnet)（本机仍可访问）"
    Write-Host ""
    Write-Host "  局域网内其他电脑访问：" -ForegroundColor Green
    Write-Host "  http://$($lan.Ip)/rflysim.com/flyeval_new/design.html" -ForegroundColor Green
    Write-Host ""
    Write-Host "  提示：对方电脑若挂了代理(Clash/Mihomo 等)，需把 $($lan.Subnet) 加进直连/绕过规则。" -ForegroundColor Yellow
} else {
    Write-Host "  局域网访问：已关闭（恢复为仅本机）" -ForegroundColor Green
    Write-Host "  http://localhost/rflysim.com/flyeval_new/design.html"
}
Write-Host "==================================================" -ForegroundColor Cyan
