@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onedir --windowed --name HexVadeInput --collect-all vgamepad --collect-all pynput --collect-all pystray --collect-all webview main.py
pause
