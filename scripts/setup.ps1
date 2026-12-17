# CareerPilot AI - Local Setup Script (Windows PowerShell, No Docker Required)
$ErrorActionPreference = "Stop"

Write-Host "=== CareerPilot AI Setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Fill in your Supabase and Gemini/Groq keys before live cloud runs." -ForegroundColor Yellow
}

if (-not (Test-Path "frontend/.env.local")) {
    @"
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=YOUR_SUPABASE_ANON_KEY
NEXT_PUBLIC_APP_URL=http://localhost:3000
"@ | Set-Content -Path "frontend/.env.local" -Encoding UTF8
    Write-Host "Created frontend/.env.local." -ForegroundColor Yellow
}

Write-Host "Setting up Python virtual environment in backend/.venv..." -ForegroundColor Cyan
Set-Location backend
if (-not (Test-Path ".venv")) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        uv venv .venv
    } else {
        python -m venv .venv
    }
}
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Set-Location ..

Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
Set-Location frontend
npm.cmd install
Set-Location ..

Write-Host "Setup complete! Next: run ./scripts/migrate.ps1 and ./scripts/seed.ps1" -ForegroundColor Green
