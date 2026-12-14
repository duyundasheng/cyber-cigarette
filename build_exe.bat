@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在使用 PyInstaller 打包 ...
python -m pip install --upgrade pyinstaller
python -m PyInstaller --onefile --noconsole --name CyberCigarette main.py

echo.
echo 打包完成：dist\CyberCigarette.exe
pause
