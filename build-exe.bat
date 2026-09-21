@echo off
python -m PyInstaller --onefile --windowed --name skill-deployer --icon=icon.ico --distpath D:\Python\dist --clean --noconfirm --add-data "index.html;." deployer.py
if errorlevel 1 (
    echo Build failed
    pause
    exit /b 1
)
echo Build successful: D:\Python\dist\skill-deployer.exe
pause
