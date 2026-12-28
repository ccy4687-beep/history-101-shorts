# Registers a free Windows Task Scheduler job to generate 3 Shorts/day in C:\History 101
# Run once in PowerShell (Right-click -> Run with PowerShell)

$ProjectDir = "C:\History 101"
$PythonExe = Join-Path $ProjectDir ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "Please run run_windows.bat once first so .venv is created in C:\History 101" -ForegroundColor Yellow
    exit 1
}

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m src.main --count 1 --upload" -WorkingDirectory $ProjectDir
$Triggers = @(
    New-ScheduledTaskTrigger -Daily -At 9:00AM
    New-ScheduledTaskTrigger -Daily -At 2:00PM
    New-ScheduledTaskTrigger -Daily -At 8:00PM
)
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries

Register-ScheduledTask -TaskName "History101_Mandarin_Shorts" `
    -Action $Action `
    -Trigger $Triggers `
    -Settings $Settings `
    -Description "Generates 3 Mandarin Global History YouTube Shorts per day in C:\History 101" `
    -Force

Write-Host "Scheduled! 3 Shorts/day will generate automatically at 09:00, 14:00, and 20:00 in C:\History 101\output" -ForegroundColor Green
