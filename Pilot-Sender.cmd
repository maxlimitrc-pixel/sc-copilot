@echo off
cd /d "%~dp0"
.live\Scripts\python.exe live.py send --pilot
pause
