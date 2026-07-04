$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Starting LifeHelper via Docker Compose..." -ForegroundColor Cyan
Set-Location $repoRoot
docker compose up --build
