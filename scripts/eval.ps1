$ErrorActionPreference = "Stop"
Set-Location backend
$py = if (Test-Path ".venv/Scripts/python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }
& $py -m scripts.run_evals
Set-Location ..
