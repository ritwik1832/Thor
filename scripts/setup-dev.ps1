# PRAJAVOICE 360 — Windows Development Setup Helper
# Usage: powershell -ExecutionPolicy Bypass -File scripts/setup-dev.ps1

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$ApiDir = Join-Path $RootDir "apps\api"
$WebDir = Join-Path $RootDir "apps\web"

Write-Host "==> Setting up PRAJAVOICE 360 environment templates..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $ApiDir ".env"))) {
    Copy-Item (Join-Path $ApiDir ".env.example") (Join-Path $ApiDir ".env")
    Write-Host "    Created apps/api/.env from template."
}
if (-not (Test-Path (Join-Path $WebDir ".env.local"))) {
    Copy-Item (Join-Path $WebDir ".env.example") (Join-Path $WebDir ".env.local")
    Write-Host "    Created apps/web/.env.local from template."
}

Write-Host "==> Setting up Python virtual environment in apps/api/.venv..." -ForegroundColor Cyan
Push-Location $ApiDir
try {
    if (-not (Test-Path ".venv\Scripts\python.exe")) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            py -3.13 -m venv .venv
        } else {
            python -m venv .venv
        }
    }
    .\.venv\Scripts\python.exe -m pip install --upgrade pip
    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
} finally {
    Pop-Location
}

Write-Host "==> Installing frontend dependencies in apps/web..." -ForegroundColor Cyan
Push-Location $WebDir
try {
    npm.cmd install
} finally {
    Pop-Location
}

Write-Host "==> Setup complete. Fill in API keys only in apps/api/.env (Phase 2+)." -ForegroundColor Green
