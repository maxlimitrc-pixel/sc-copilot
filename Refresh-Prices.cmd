@echo off
cd /d "%~dp0"
py -3 knowledge.py --refresh
if errorlevel 1 echo Update failed. Existing offline data retained.
pause
