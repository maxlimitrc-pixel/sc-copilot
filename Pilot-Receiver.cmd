@echo off
cd /d "%~dp0"
.live\Scripts\python.exe live.py receive --pilot
pause
