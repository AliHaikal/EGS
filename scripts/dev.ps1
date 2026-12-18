# One command to run EGS locally:  .\scripts\dev.ps1
# Add -Fresh to reload the demo data (seed_demo --reset). Your past events archive is not touched.
param([switch]$Fresh)
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"

# Use the project's virtual environment if there is one (venv, .venv or env)
$py = "python"
foreach ($v in "venv", ".venv", "env") {
  foreach ($base in $backend, $root) {
    $cand = Join-Path $base "$v\Scripts\python.exe"
    if (Test-Path $cand) { $py = $cand; break }
  }
  if ($py -ne "python") { break }
}

Push-Location $backend
& $py manage.py migrate
if ($Fresh) { & $py manage.py seed_demo --reset }
Pop-Location

if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
  Push-Location $frontend; npm install; Pop-Location
}

# Backend in its own window, frontend here. Close both windows to stop.
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$backend'; & '$py' manage.py runserver"
Start-Sleep -Seconds 2
Start-Process "http://localhost:5173"
Set-Location $frontend
npm run dev
