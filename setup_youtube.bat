@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo   History 101 - YouTube ^& GitHub Setup (Part 2 + 3)
echo   Folder: %CD%
echo ==================================================

set "PY_CMD="
py -3 --version >nul 2>nul && set "PY_CMD=py -3"
if not defined PY_CMD (
    python --version >nul 2>nul && set "PY_CMD=python"
)

if not defined PY_CMD (
    echo [!] Python 3 is not installed yet. Installing Python 3.12 via winget...
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    echo.
    echo [!] Python installed! Please CLOSE this window and double-click setup_youtube.bat again.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creating Python virtual environment...
    %PY_CMD% -m venv .venv
)

echo [2/2] Installing YouTube OAuth package...
.venv\Scripts\pip.exe install -q google-auth-oauthlib

.venv\Scripts\python.exe scripts\setup_youtube_oauth.py
pause
