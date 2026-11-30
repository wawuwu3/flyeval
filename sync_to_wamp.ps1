# FlyEval - One-click sync to WAMP
# Copies the repo to the WAMP web root, excluding version control, data,
# logs, secrets, backups, deploy scripts and local preview files.
# Usage:
#   Double-click sync_to_wamp.bat   (recommended)
#   or:  powershell -ExecutionPolicy Bypass -File .\sync_to_wamp.ps1
#   or with custom paths:  .\sync_to_wamp.ps1 -RepoRoot "D:\repo" -WebRoot "C:\wamp\www\site"

param(
    [string]$RepoRoot = "G:\rflysim.com",
    [string]$WebRoot  = "C:\wamp\www\rflysim.com"
)

$ErrorActionPreference = "Stop"
$siteRoot = Join-Path $WebRoot "flyeval_new"

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "  FlyEval  ->  WAMP  sync" -ForegroundColor Cyan
Write-Host "  Source: $RepoRoot"
Write-Host "  Target: $WebRoot"
Write-Host "==================================================" -ForegroundColor Cyan

# 1) Validate source
if (-not (Test-Path $RepoRoot)) {
    Write-Host "[ERROR] Source repo not found: $RepoRoot" -ForegroundColor Red
    exit 1
}

# 2) Ensure target exists
New-Item -ItemType Directory -Force -Path $WebRoot | Out-Null

# 3) Sync with robocopy
Write-Host ""
Write-Host "[1/3] Copying files (robocopy)..." -ForegroundColor Yellow
$excludeDirs  = @(".git", ".data", "logreport", "prototypes")
$excludeFiles = @(".env", ".env.backup_*", "*.backup_*", "Thumbs.db",
                  "sync_to_wamp.ps1", "sync_to_wamp.bat",
                  "nav-preview.html", "flyeval-demo.html")

robocopy $RepoRoot $WebRoot /E /XD $excludeDirs /XF $excludeFiles /R:1 /W:1 /NFL /NDL /NP
$rc = $LASTEXITCODE

# robocopy exit codes: 0-7 = success, >=8 = failure
if ($rc -ge 8) {
    Write-Host "[ERROR] robocopy failed with code $rc." -ForegroundColor Red
    Write-Host "        Tip: if it is a permission error, run this script as Administrator." -ForegroundColor Red
    exit $rc
}
Write-Host "[OK] Files synced (robocopy code $rc)." -ForegroundColor Green

# 4) Ensure writable log dirs (excluded from copy, must exist for the app)
Write-Host ""
Write-Host "[2/3] Ensuring writable log directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path (Join-Path $siteRoot "logreport") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $WebRoot  "logreport") | Out-Null
Write-Host "[OK] logreport directories ready." -ForegroundColor Green

# 5) Done
Write-Host ""
Write-Host "[3/3] Done." -ForegroundColor Green
Write-Host "Open: http://localhost/rflysim.com/flyeval_new/design.html" -ForegroundColor Cyan
