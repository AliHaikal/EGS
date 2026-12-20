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

# Local database = SQLite file (no PostgreSQL needed). Live updates use in-memory channels.
$env:USE_SQLITE = "True"
$env:USE_INMEMORY_CHANNELS = "True"

# Remember it in backend\.env (git-ignored) so a plain "python manage.py ..." works too
$envFile = Join-Path $backend ".env"
if (-not (Test-Path $envFile) -or -not (Select-String -Path $envFile -Pattern "^USE_SQLITE" -Quiet)) {
  Add-Content $envFile "`nUSE_SQLITE=True`nUSE_INMEMORY_CHANNELS=True`nDEBUG=True"
}

# Quick safety copy of your data each time you start (see scripts\backup.ps1 to choose where it goes)
if (Test-Path (Join-Path $backend "db.sqlite3")) { & (Join-Path $PSScriptRoot "backup.ps1") | Out-Null }

Push-Location $backend
$firstRun = -not (Test-Path "db.sqlite3")
& $py manage.py migrate
if ($Fresh -or $firstRun) { & $py manage.py seed_demo --reset }
# The real admin account (there is only one). Asked once, the password is hidden and never saved in git.
$hasAdmin = & $py manage.py shell -c "from django.contrib.auth import get_user_model as g; print(g().objects.filter(role='ADMIN').exists())"
if ($hasAdmin -notmatch "True") {
  Write-Host "`nCreate the admin account" -ForegroundColor Yellow
  $u = Read-Host "Admin username"
  $e = Read-Host "Admin email"
  $n = Read-Host "Full name"
  & $py manage.py create_admin --username $u --email $e --full-name $n
}
# Real past events from data\archive\*.md (already-imported events are skipped, so this is safe every time)
$files = Get-ChildItem (Join-Path $root "data\archive") -Filter *.md | ForEach-Object { $_.FullName }
if ($files) { & $py manage.py import_archive @files --commit }
Pop-Location

if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
  Push-Location $frontend; npm install; Pop-Location
}

# Backend in its own window, frontend here. Close both windows to stop.
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$env:USE_SQLITE='True'; `$env:USE_INMEMORY_CHANNELS='True'; Set-Location '$backend'; & '$py' -m daphne -p 8000 config.asgi:application"
Start-Sleep -Seconds 2
Start-Process "http://localhost:5173"
Set-Location $frontend
npm run dev
