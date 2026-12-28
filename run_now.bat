@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Running weekly trend collection now (10-15 min). Keep this window open.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\run_weekly.ps1"
pause
