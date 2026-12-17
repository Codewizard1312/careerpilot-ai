$ErrorActionPreference = "Stop"
Write-Host "Starting CareerPilot AI Backend (http://localhost:8000) and Frontend (http://localhost:3000)..." -ForegroundColor Cyan
$py = if (Test-Path "backend/.venv/Scripts/python.exe") { "$PWD/backend/.venv/Scripts/python.exe" } else { "python" }
Start-Process -FilePath $py -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000" -WorkingDirectory "$PWD/backend"
Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory "$PWD/frontend"
