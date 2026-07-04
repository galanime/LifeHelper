param(
    [switch]$WithWorker
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $repoRoot "backend"
$frontendRoot = Join-Path $repoRoot "frontend"

function Resolve-PythonCommand {
    param([string]$ProjectRoot)

    $venvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    $venvConfig = Join-Path $ProjectRoot ".venv\pyvenv.cfg"

    if ((Test-Path $venvPython) -and (Test-Path $venvConfig)) {
        return ".\.venv\Scripts\python.exe"
    }

    if (Get-Command py -ErrorAction SilentlyContinue) {
        return "py"
    }

    return "python"
}

$backendPython = Resolve-PythonCommand $backendRoot
$backendCommand = "$backendPython -m uvicorn app.main:app --reload"
$workerCommand = "$backendPython -m celery -A app.tasks worker --loglevel=info"
$frontendCommand = "npm.cmd run dev -- --host 0.0.0.0"

Write-Host "Starting LifeHelper local development services..." -ForegroundColor Cyan

Write-Host "1. Backend API" -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCommand -WorkingDirectory $backendRoot -WindowStyle Normal

if ($WithWorker) {
    Write-Host "2. Celery worker" -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $workerCommand -WorkingDirectory $backendRoot -WindowStyle Normal
}

Write-Host "3. Frontend dev server" -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCommand -WorkingDirectory $frontendRoot -WindowStyle Normal

Write-Host "Done. Separate terminal windows were opened for each service." -ForegroundColor Green
