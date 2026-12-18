@echo off
cd /d "%~dp0"
if exist .sensor\Scripts\python.exe (.sensor\Scripts\python.exe sensor.py --main) else (py -3 sensor.py --main)
pause
