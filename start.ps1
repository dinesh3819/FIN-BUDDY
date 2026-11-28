# Starts the API (http://127.0.0.1:8001) in a new window and the web app (http://localhost:5173) here.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Start-Process -FilePath ".\backend\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app","--port","8001" -WorkingDirectory "backend"
Write-Host "API starting in a separate window… open http://localhost:5173 when the web app is ready."
Set-Location frontend
npm run dev
