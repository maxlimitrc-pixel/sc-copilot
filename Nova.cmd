@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python flight_voice.py --wake) else (py -3 flight_voice.py --wake)
if errorlevel 1 pause
