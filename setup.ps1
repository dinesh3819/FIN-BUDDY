# One-time setup for Windows (PowerShell). Requires Python 3.10+ and Node.js 18+.
#   Right-click → Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Set-Location backend
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -q --upgrade pip
.\.venv\Scripts\pip install -q -r requirements-dev.txt
Write-Host "==> Training NLU models (about 30 seconds)"
.\.venv\Scripts\python -m scripts.train_models | Out-Null
Set-Location ..\frontend
npm install --silent
Set-Location ..
Write-Host "`nSetup complete. Start the app with:  powershell -ExecutionPolicy Bypass -File start.ps1"
