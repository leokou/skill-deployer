@echo off
rem ================================================
rem   Skill Deployer - one-click launcher (source mode)
rem   NOTE: keep this file ASCII-only on purpose.
rem   cmd reads bat files with the local codepage;
rem   non-ASCII text breaks command parsing.
rem
rem   Why interpreter detection: PATH usually points at a bare
rem   Python (managed runtime etc.) WITHOUT pywebview, so the app
rem   used to fail and you had to fall back to the packaged exe --
rem   which then keeps running an OUTDATED index.html.
rem
rem   This script also guarantees a desktop shortcut exists
rem   (with the app icon). The shortcut name is Chinese; it is
rem   built from [char] codepoints so that no non-ASCII byte is
rem   ever written into this file.
rem ================================================

set "PY="
set "PYW="

where pyw >nul 2>&1
if not errorlevel 1 set "HAS_PYW=1"

rem --- 1) newest registered interpreter that already has pywebview ---
call :try_py 3.14
call :try_py 3.13
call :try_py 3.12
call :try_py 3.11
call :try_py 3.10
call :try_py 3.9
call :try_py 3.8

rem --- 2) `python` on PATH, when it already has pywebview ---
if not defined PY (
    python -c "import webview" >nul 2>&1
    if not errorlevel 1 (
        set "PY=python"
        if defined HAS_PYW (set "PYW=pythonw") else (set "PYW=python")
    )
)

rem --- 3) last resort: plain `python` exists, install pywebview into it ---
if not defined PY (
    python --version >nul 2>&1
    if not errorlevel 1 (
        echo [INFO] Installing pywebview...
        python -m pip install pywebview
        if not errorlevel 1 (
            set "PY=python"
            if defined HAS_PYW (set "PYW=pythonw") else (set "PYW=python")
        )
    )
)

if not defined PY (
    echo [ERROR] No Python interpreter with pywebview was found.
    echo         Install Python 3.8+ and run:
    echo             python -m pip install pywebview
    pause
    exit /b 1
)

rem --- desktop shortcut "Skill <one-click-deploy>", icon = icon.ico ---
rem   Recreated only when missing or pointing somewhere else, so it
rem   self-heals if this folder is moved. WindowStyle 7 = minimized,
rem   which hides the console window of this bat.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $n='Skill '+[char]0x4E00+[char]0x952E+[char]0x90E8+[char]0x7F72+'.lnk'; $l=Join-Path $d $n; $w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut($l); if ((Test-Path $l) -and ($s.TargetPath -eq '%~f0')) { exit 0 }; $s.TargetPath='%~f0'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0icon.ico,0'; $s.WindowStyle=7; $s.Description='Skill Deployer - one-click skill deployment'; $s.Save()" >nul 2>&1

echo Starting Skill Deployer in SOURCE mode: %PY%
echo (edits to index.html / deployer.py take effect after a restart)
echo The app window should open now. This console will close.
start "" /b %PYW% "%~dp0deployer.py"
exit /b 0

:try_py
if defined PY exit /b 0
py -%1 -c "import webview" >nul 2>&1
if errorlevel 1 exit /b 0
set "PY=py -%1"
if defined HAS_PYW (set "PYW=pyw -%1") else (set "PYW=py -%1")
exit /b 0
