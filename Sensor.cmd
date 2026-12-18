@echo off
cd /d "%~dp0"
if exist .sensor\Scripts\python.exe (.sensor\Scripts\python.exe sensor.py) else (py -3 sensor.py)
pause
