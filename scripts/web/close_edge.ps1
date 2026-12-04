# Close the Edge instance started for ml-lab-report (matched by --user-data-dir).
# Never touches the user's default-profile browser.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File close_edge.ps1 [-UserDataDir E:\edgeprof-ml-report]
param(
  [string]$UserDataDir = ''
)
$ErrorActionPreference = 'Continue'
$web = Split-Path -Parent $MyInvocation.MyCommand.Path
$skillRoot = Split-Path -Parent (Split-Path -Parent $web)
$cfgPath = Join-Path $skillRoot 'config.json'
$cfg = $null
if (Test-Path $cfgPath) { try { $cfg = Get-Content $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $cfg = $null } }
$port = if ($env:MLREPORT_EDGE_PORT) { [int]$env:MLREPORT_EDGE_PORT } elseif ($cfg -and $cfg.edge_port) { [int]$cfg.edge_port } else { 9222 }
if (-not $UserDataDir) {
  $UserDataDir = if ($env:MLREPORT_EDGE_PROFILE) { $env:MLREPORT_EDGE_PROFILE } elseif ($cfg -and $cfg.edge_profile) { $cfg.edge_profile } else { 'E:\edgeprof-ml-report' }
}
$procs = @(Get-CimInstance Win32_Process -Filter "Name='msedge.exe'")
$ours = @($procs | Where-Object { $_.CommandLine -and $_.CommandLine -like ('*' + $UserDataDir + '*') })
if (-not $ours) {
  Write-Output ('no edge instance for user-data-dir: ' + $UserDataDir)
  exit 0
}
Write-Output ('closing ' + $ours.Count + ' process(es)')
foreach ($p in ($ours | Sort-Object ProcessId -Descending)) {
  try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop } catch {}
}
Start-Sleep -Seconds 2
$left = @(Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine -like ('*' + $UserDataDir + '*') })
$others = @(Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { -not ($_.CommandLine -and $_.CommandLine -like ('*' + $UserDataDir + '*')) })
Write-Output ('left=' + $left.Count + '  other-msedge-kept=' + $others.Count)
$alive = $false
try { $null = Invoke-RestMethod ('http://127.0.0.1:' + $port + '/json/version') -TimeoutSec 2; $alive = $true } catch {}
Write-Output ('port' + $port + '=' + $(if ($alive) { 'open' } else { 'closed' }))
if ($left.Count -gt 0) { exit 1 } else { exit 0 }
