@echo off
REM One-click: set up local flyeval.com domain + LAN access.
REM Edits hosts / Apache vhost / firewall, then restarts Apache.
REM These need admin rights, so this launcher self-elevates.
REM
REM Double-click to run.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrator privileges...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_flyeval_local.ps1"
echo.
pause
