@echo off
rem ================================================
rem   Skill Deployer - build single-file exe
rem   NOTE: keep this file ASCII-only on purpose
rem   (cmd reads bat files with the local codepage).
rem
rem   Interpreter detection matters: the bare `python` on PATH
rem   may have neither pywebview nor PyInstaller. We pick the
rem   newest registered interpreter that has BOTH.
rem ================================================

rem   Build inside the project folder, so every relative path
rem   (deployer.py, index.html, icon.ico, dist\) resolves here.
cd /d "%~dp0"

set "BPY="
call :try_py 3.14
call :try_py 3.13
call :try_py 3.12
call :try_py 3.11
call :try_py 3.10
call :try_py 3.9
call :try_py 3.8

if not defined BPY (
    echo [ERROR] No interpreter with pywebview + PyInstaller found.
    echo         Run:  py -3 -m pip install pywebview pyinstaller
    pause
    exit /b 1
)

echo Building with: %BPY%
%BPY% -m PyInstaller --onefile --windowed --name skill-deployer --icon=icon.ico --distpath "dist" --clean --noconfirm --add-data "index.html;." deployer.py
if errorlevel 1 (
    echo Build failed
    pause
    exit /b 1
)
echo Build successful: %~dp0dist\skill-deployer.exe
pause
exit /b 0

:try_py
if defined BPY exit /b 0
py -%1 -c "import webview, PyInstaller" >nul 2>&1
if errorlevel 1 exit /b 0
set "BPY=py -%1"
exit /b 0
