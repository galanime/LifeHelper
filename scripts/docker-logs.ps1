param(
    [string[]]$Services = @("backend", "worker", "frontend", "redis", "postgres"),
    [int]$Tail = 150
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Set-Location $repoRoot
docker compose logs --tail $Tail @Services
