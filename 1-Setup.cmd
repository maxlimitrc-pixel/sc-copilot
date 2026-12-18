@echo off
cd /d "%~dp0"
py -3.12 -m venv .live
if errorlevel 1 goto fail
.live\Scripts\python.exe -m pip install "grpcio>=1.65,<2" "protobuf>=7.35.1,<8" "cryptography>=44,<51" "numpy>=2" "pillow>=10" "opencv-python-headless>=4.10"
if errorlevel 1 goto fail
echo Installation completed.
goto end
:fail
echo Setup failed. Check Python 3.12 and your internet connection.
:end
pause
