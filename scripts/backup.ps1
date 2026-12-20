# Backs up the database and pictures into one zip.   .\scripts\backup.ps1
# Put the zip in a synced folder (OneDrive / Google Drive) or a USB stick so a lost PC does not lose the data:
#   .\scripts\backup.ps1 -To "$env:USERPROFILE\OneDrive\EGS-backups"
param([string]$To = (Join-Path ([Environment]::GetFolderPath("MyDocuments")) "EGS-backups"))
$backend = Join-Path (Split-Path -Parent $PSScriptRoot) "backend"
New-Item -ItemType Directory -Force -Path $To | Out-Null
$stamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$tmp = Join-Path $env:TEMP "egs-backup-$stamp"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
if (Test-Path "$backend\db.sqlite3") { Copy-Item "$backend\db.sqlite3" $tmp }
if (Test-Path "$backend\media") { Copy-Item "$backend\media" $tmp -Recurse }
$zip = Join-Path $To "egs-backup-$stamp.zip"
Compress-Archive -Path "$tmp\*" -DestinationPath $zip -Force
Remove-Item $tmp -Recurse -Force
# keep the newest 10 backups
Get-ChildItem $To -Filter "egs-backup-*.zip" | Sort-Object LastWriteTime -Descending | Select-Object -Skip 10 | Remove-Item -Force
Write-Host "Backup saved: $zip" -ForegroundColor Green
Write-Host "To restore: unzip it and copy db.sqlite3 and media back into the backend folder."
