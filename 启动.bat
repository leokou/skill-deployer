@echo off
rem ================================================
rem   Skill Deployer - one-click launcher
rem   NOTE: keep this file ASCII-only on purpose.
rem   cmd reads bat files with the local codepage;
rem   non-ASCII text breaks command parsing.
rem ================================================

rem Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.8+.
    pause
    exit /b 1
)

rem Check pywebview
python -c "import webview" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing pywebview...
    pip install pywebview
    if errorlevel 1 (
        echo [ERROR] Failed to install pywebview.
        pause
        exit /b 1
    )
)

echo Starting Skill Deployer...
echo The app window should open now. This console will close.
start "" /b pythonw "%~dp0deployer.py"
timeout /t 2 >nul
exit /b 0
