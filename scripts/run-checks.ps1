# PRAJAVOICE 360 — Local Verification Runner
# Usage: powershell -ExecutionPolicy Bypass -File scripts/run-checks.ps1

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$ApiDir = Join-Path $RootDir "apps\api"
$WebDir = Join-Path $RootDir "apps\web"

Write-Host "==> Running backend checks (ruff + pytest)..." -ForegroundColor Cyan
Push-Location $ApiDir
try {
    .\.venv\Scripts\ruff.exe check .
    .\.venv\Scripts\pytest.exe -v
} finally {
    Pop-Location
}

Write-Host "==> Running frontend checks (lint + typecheck + test + build)..." -ForegroundColor Cyan
Push-Location $WebDir
try {
    npm.cmd run lint
    npx.cmd tsc --noEmit
    npm.cmd test
    npm.cmd run build
} finally {
    Pop-Location
}

Write-Host "==> All checks passed." -ForegroundColor Green
