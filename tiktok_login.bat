@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo TikTok Creative Center login window opens. Log in, then come back here and press Enter.
python scripts\tiktok_cc.py login
pause
