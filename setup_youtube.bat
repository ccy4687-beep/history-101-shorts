@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo   History 101 - YouTube & GitHub Setup (Part 2 + 3)
echo   Folder: %CD%
echo ==================================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creating Python virtual environment...
    python -m venv .venv
)

echo [2/2] Installing YouTube OAuth package...
.venv\Scripts\pip.exe install -q google-auth-oauthlib

.venv\Scripts\python.exe scripts\setup_youtube_oauth.py
pause
