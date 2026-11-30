# FlyEval - 本地 flyeval.com 域名 + 局域网访问 一键配置
#
# 作用（本地开发环境，不改仓库代码）：
#   1) hosts 加 127.0.0.1 flyeval.com     → 本机可用 http://flyeval.com/ 打开评估页
#   2) 启用 Apache 虚拟主机，flyeval.com → c:/wamp/www/rflysim.com（评估站根）
#   3) www 目录放行本机网段              → 局域网设备可用 http://<本机IP>/rflysim.com/ 访问
#   4) 防火墙放行入站 TCP 80
#   5) 语法检查通过后重启 Apache 生效
#
# 用法：双击 setup_flyeval_local.bat（自动提权）；或管理员 PowerShell 运行本脚本。
# 安全：改动前全部备份；httpd -t 语法检查不过则自动回滚，绝不留坏配置。
#
# 注意：
#   - 只把 flyeval.com 写进 hosts，不写 rflysim.com——避免 rflysim.com→/doc/ 的跳转被本地劫持。
#   - Require local 必须保留（127.0.0.1 不属于局域网段，只留网段会把本机也 403）。
#   - 局域网对方电脑若挂代理(Clash/Mihomo)，需把本机网段加进其直连/绕过规则。

param(
    [string]$ApacheDir = "C:\wamp\bin\apache\apache2.4.9",
    [string]$Service   = "wampapache",
    [string]$SiteDir   = "c:/wamp/www/rflysim.com"
)
$ErrorActionPreference = "Stop"
$Conf      = Join-Path $ApacheDir "conf\httpd.conf"
$Vhosts    = Join-Path $ApacheDir "conf\extra\httpd-vhosts.conf"
$Httpd     = Join-Path $ApacheDir "bin\httpd.exe"
$HostsFile = "$env:windir\System32\drivers\etc\hosts"
$marker    = "#   onlineoffline tag - don't remove"
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $pr = New-Object Security.Principal.WindowsPrincipal($id)
    return $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-LanSubnet {
    # 只挑真实局域网网卡：排除回环、APIPA(169.254)、Mihomo/Clash 代理虚拟网卡(198.18)
    $all = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
        $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.IPAddress -notlike "198.18.*"
    }
    $lan = $all | Where-Object {
        $_.IPAddress -like "192.168.*" -or $_.IPAddress -like "10.*" -or $_.IPAddress -match "^172\.(1[6-9]|2[0-9]|3[01])\."
    } | Select-Object -First 1
    if ($null -eq $lan) { return $null }
    $o = $lan.IPAddress -split '\.'
    return [pscustomobject]@{ Ip=$lan.IPAddress; Subnet="$($o[0]).$($o[1]).$($o[2]).0/$($lan.PrefixLength)"; Alias=$lan.InterfaceAlias }
}

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "  FlyEval  本地 flyeval.com + 局域网访问 配置" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan

if (-not (Test-Admin)) {
    Write-Host "[错误] 需要管理员权限（改 hosts / Apache 配置 / 重启服务 / 防火墙）。" -ForegroundColor Red
    Write-Host "       请双击 setup_flyeval_local.bat（会自动提权）。" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $Conf))   { throw "找不到 httpd.conf：$Conf" }
if (-not (Test-Path $Vhosts)) { throw "找不到 httpd-vhosts.conf：$Vhosts" }

$lan = Get-LanSubnet
if ($null -eq $lan) { Write-Host "[警告] 未检测到局域网 IPv4，将只配 flyeval.com、跳过局域网放行。" -ForegroundColor Yellow }
else { Write-Host "  局域网网卡：$($lan.Alias)  IP=$($lan.Ip)  网段=$($lan.Subnet)" }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"

# ---- 1) 备份 ----
Copy-Item $Conf   "$Conf.bak_setup_$stamp"
Copy-Item $Vhosts "$Vhosts.bak_setup_$stamp"
Copy-Item $HostsFile "$HostsFile.bak_setup_$stamp"
Write-Host ""
Write-Host "[1/6] 已备份 httpd.conf / httpd-vhosts.conf / hosts（后缀 .bak_setup_$stamp）"

# ---- 2) hosts：只加 flyeval.com（幂等） ----
$hlines = @([System.IO.File]::ReadAllLines($HostsFile) | Where-Object { $_ -notmatch '^\s*127\.0\.0\.1\s+(www\.)?flyeval\.com\s*$' })
$hlines += "127.0.0.1  flyeval.com"
[System.IO.File]::WriteAllLines($HostsFile, $hlines, $utf8NoBom)
Write-Host "[2/6] hosts 已加 127.0.0.1 flyeval.com"

# ---- 3) httpd.conf：启用 vhosts include + 局域网放行 ----
$confText = [System.IO.File]::ReadAllText($Conf)
# 3a 启用 vhosts include（取消注释）
$confText = [regex]::Replace($confText, '(?m)^\s*#\s*Include\s+conf/extra/httpd-vhosts\.conf\s*$', 'Include conf/extra/httpd-vhosts.conf')
# 3b www 目录块：保留 Require local，追加 Require ip 网段
if ($null -ne $lan) {
    $rx = [regex]("(?m)" + [regex]::Escape($marker) + "\r?\n[ \t]*Require local[ \t]*\r?\n(?<extra>(?:[ \t]*Require ip[^\r\n]*\r?\n)*)")
    $m = $rx.Match($confText)
    if (-not $m.Success) { throw "httpd.conf 未找到 onlineoffline 标记块，请人工检查第 279 行附近。" }
    $repl = "$marker`r`n    Require local`r`n    Require ip $($lan.Subnet)`r`n"
    $confText = $confText.Substring(0, $m.Index) + $repl + $confText.Substring($m.Index + $m.Length)
}
[System.IO.File]::WriteAllText($Conf, $confText, $utf8NoBom)
$msg3 = "[3/6] httpd.conf 已启用 vhosts include"
if ($null -ne $lan) { $msg3 += " + 放行网段 $($lan.Subnet)" }
Write-Host $msg3

# ---- 4) httpd-vhosts.conf：默认 vhost + flyeval vhost ----
$vh = @"
# ================================================================
#  由 setup_flyeval_local.ps1 生成于 $stamp
#  原始内容见备份 httpd-vhosts.conf.bak_setup_$stamp
# ================================================================

# 默认站点：localhost 及用 IP 直接访问（局域网）都走 www 根
<VirtualHost *:80>
    ServerName localhost
    DocumentRoot "c:/wamp/www/"
</VirtualHost>

# flyeval.com -> 评估站根目录（index.html 即新版评估页）
<VirtualHost *:80>
    ServerName flyeval.com
    ServerAlias www.flyeval.com
    DocumentRoot "$SiteDir"
</VirtualHost>
"@
[System.IO.File]::WriteAllText($Vhosts, $vh, $utf8NoBom)
Write-Host "[4/6] httpd-vhosts.conf 已写入（默认 vhost + flyeval.com）"

# ---- 5) 语法检查（失败则全回滚） ----
$tmpO = [System.IO.Path]::GetTempFileName(); $tmpE = [System.IO.Path]::GetTempFileName()
$p = Start-Process -FilePath $Httpd -ArgumentList "-t" -NoNewWindow -Wait -PassThru -RedirectStandardOutput $tmpO -RedirectStandardError $tmpE
$check = ((Get-Content $tmpE -Raw) + (Get-Content $tmpO -Raw)).Trim()
Remove-Item $tmpO, $tmpE -Force -ErrorAction SilentlyContinue
if ($p.ExitCode -ne 0) {
    Copy-Item "$Conf.bak_setup_$stamp"   $Conf   -Force
    Copy-Item "$Vhosts.bak_setup_$stamp" $Vhosts -Force
    Write-Host "[5/6] 语法检查失败，已回滚 httpd.conf / httpd-vhosts.conf：" -ForegroundColor Red
    Write-Host $check -ForegroundColor Red
    Write-Host "       （hosts 改动无害，保留；如需也可从备份恢复）" -ForegroundColor Yellow
    exit 1
}
Write-Host "[5/6] 语法检查通过：$check" -ForegroundColor Green

# ---- 6) 防火墙 80 + 重启 Apache + 刷 DNS ----
$ruleName = "FlyEval HTTP 80 (Apache)"
Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow -Profile Any | Out-Null
try {
    Restart-Service $Service -ErrorAction Stop
} catch {
    Write-Host "[6/6] Apache 重启失败：$($_.Exception.Message)" -ForegroundColor Red
    Write-Host "       请用 WAMP 托盘 -> Restart All Services 手动重启。" -ForegroundColor Yellow
    exit 1
}
ipconfig /flushdns | Out-Null
Write-Host "[6/6] 防火墙已放行 80、Apache 已重启、DNS 缓存已刷新" -ForegroundColor Green

# ---- 结果 ----
Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "  配置完成" -ForegroundColor Green
Write-Host "--------------------------------------------------"
Write-Host "  本机访问评估页 : http://flyeval.com/" -ForegroundColor Green
if ($null -ne $lan) {
    Write-Host "  局域网其他设备 : http://$($lan.Ip)/rflysim.com/" -ForegroundColor Green
    Write-Host ""
    Write-Host "  提示：对方电脑若挂代理(Clash/Mihomo)，把 $($lan.Subnet) 加进其直连/绕过规则。" -ForegroundColor Yellow
}
Write-Host "  回滚：把 .bak_setup_$stamp 三个备份覆盖回去并重启 Apache 即可。" -ForegroundColor DarkGray
Write-Host "==================================================" -ForegroundColor Cyan
