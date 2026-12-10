@echo off
REM Build ZeroHub standalone .exe using PyInstaller
REM Requires: pip install pyinstaller

if exist build rmdir /s /q build
if exist dist\ZeroHub rmdir /s /q dist\ZeroHub

pyinstaller --onefile --windowed --name "ZeroHub" --icon="assets\icon.ico" --add-data "assets;assets" --collect-data certifi main.py

echo.
echo ============================================
echo Build complete! Output in dist/ZeroHub.exe
echo ============================================
pause