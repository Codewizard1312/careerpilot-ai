$ErrorActionPreference = "Stop"
Write-Host "=== Running Backend Tests ===" -ForegroundColor Cyan
Set-Location backend
$py = if (Test-Path ".venv/Scripts/python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }
& $py -m pytest -v
Set-Location ..

Write-Host "=== Running Frontend Checks ===" -ForegroundColor Cyan
Set-Location frontend
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run test:unit
Set-Location ..
