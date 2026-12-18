@echo off
cd /d "%~dp0"
py -3 -m venv .sensor
if errorlevel 1 goto fail
.sensor\Scripts\python.exe -m pip install "grpcio>=1.65,<2" "protobuf>=7.35.1,<8" "pillow>=10" "opencv-python-headless>=4.10" "numpy>=2"
if errorlevel 1 goto fail
echo Ready. Start Sensor.cmd
pause
exit /b
:fail
echo Setup failed. Check Python 3.12 x64 with py launcher and internet access.
pause
