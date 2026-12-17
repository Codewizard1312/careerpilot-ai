$ErrorActionPreference = "Stop"
Set-Location backend
$py = if (Test-Path ".venv/Scripts/python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }
& $py -m alembic upgrade head
Set-Location ..
