@echo off
REM One-click: toggle FlyEval LAN access on/off (Apache "Require ip" + restart).
REM Restarting Apache needs admin rights, so this launcher self-elevates.
REM
REM Double-click  -> toggle (on <-> off)
REM Status only (no admin needed):
REM   powershell -ExecutionPolicy Bypass -File .\toggle_lan_access.ps1 -Action status

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrator privileges...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0toggle_lan_access.ps1" -Action toggle
echo.
pause
