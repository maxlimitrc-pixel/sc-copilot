@echo off
cd /d "%~dp0"
if "%~1"=="" (
echo Drag your full defaultProfile.xml onto Check-Defaults.cmd
) else (
py -3.12 build_profiles.py "%~1"
)
pause
