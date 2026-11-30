@echo off
REM One-click: sync FlyEval repo to WAMP web root
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sync_to_wamp.ps1"
echo.
pause
