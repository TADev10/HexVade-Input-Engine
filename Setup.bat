@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install vgamepad==0.1.0 pynput==1.7.7 pystray pillow pyinstaller pywebview==5.4 || goto fail
echo Setup complete. Run Start.bat.
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.11 x64 and ViGEmBus, then retry.
pause
