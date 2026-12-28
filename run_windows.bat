@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo   History 101 - Mandarin Global History Shorts
echo   Location: %CD%
echo ==================================================

where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo [!] FFmpeg not found. Installing via winget...
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
    echo [!] Please close and reopen this window after FFmpeg finishes installing.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating Python virtual environment...
    python -m venv .venv
)

echo [2/3] Installing dependencies...
.venv\Scripts\pip.exe install -q -r requirements.txt

echo [3/3] Generating next Mandarin History Short...
.venv\Scripts\python.exe -m src.main --count 1

echo.
echo Done! Check the "output" folder inside %CD%
pause
