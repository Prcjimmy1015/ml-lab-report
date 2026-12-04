# One-stop status / inventory for the ml-lab-report workspace (ASCII only!)
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File mlreport.ps1 -Action status [-Workspace <dir>]
param(
  [string]$Action = 'status',
  [string]$Workspace = ''
)
$ErrorActionPreference = 'Stop'
$web = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Workspace) { $Workspace = (Get-Location).Path }

function Show-Status {
  Write-Output ("== workspace: " + $Workspace)
  $testDir = Join-Path $Workspace 'test'
  if (Test-Path $testDir) {
    Get-ChildItem $testDir -File | Sort-Object Name | ForEach-Object {
      "   {0,-46} {1,7} KB" -f $_.Name, [math]::Round($_.Length / 1KB)
    }
  }
  $work = Join-Path $testDir 'work'
  if (Test-Path $work) {
    $n = (Get-ChildItem $work -File -ErrorAction SilentlyContinue | Measure-Object).Count
    Write-Output ("   [work] " + $n + " files (not cleaned)")
    Get-ChildItem $work -Filter 'nb_*.json' -ErrorAction SilentlyContinue | ForEach-Object { "      nb: " + $_.Name }
  } else {
    Write-Output "   [work] cleaned"
  }
  $prof = if ($env:MLREPORT_EDGE_PROFILE) { $env:MLREPORT_EDGE_PROFILE } else { 'E:\edgeprof-ml-report' }
  if (Test-Path $prof) {
    $mb = [math]::Round((Get-ChildItem $prof -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB, 1)
    Write-Output ("== edge profile: " + $mb + " MB")
  } else {
    Write-Output "== edge profile: missing"
  }
  Write-Output ("== msedge processes: " + (Get-Process msedge -ErrorAction SilentlyContinue).Count)
  $cache = Join-Path $web 'tasks_cache.json'
  if (Test-Path $cache) {
    try {
      $c = Get-Content $cache -Raw -Encoding UTF8 | ConvertFrom-Json
      Write-Output ("== task cache: " + @($c.PSObject.Properties).Count + " entries")
    } catch {
      Write-Output "== task cache: unreadable"
    }
  } else {
    Write-Output "== task cache: none"
  }
}

function Show-Pages {
  $testDir = Join-Path $Workspace 'test'
  $list = Get-ChildItem $testDir -Filter '*.docx' | Where-Object { $_.Name -notlike '*_*' -or $_.Name -notlike '*模板*' }
  $list = Get-ChildItem $testDir -Filter '*.docx' | Where-Object { $_.Name -notmatch '模板' }
  if (-not $list) { Write-Output 'no report'; return }
  $tmp = Join-Path $env:TEMP ('mlpages_' + [guid]::NewGuid().ToString('N') + '.txt')
  $list.FullName | Set-Content -LiteralPath $tmp -Encoding UTF8
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $web 'page_count.ps1') -ListFile $tmp
  Remove-Item $tmp -ErrorAction SilentlyContinue
}

function Invoke-Clean {
  # kill browser -> prune profile -> remove intermediate work dirs
  $n = (Get-Process msedge -ErrorAction SilentlyContinue).Count
  if ($n -gt 0) { taskkill /F /IM msedge.exe 2>&1 | Out-Null; Start-Sleep -Seconds 2 }
  Write-Output ("== msedge killed: " + $n + " -> " + (Get-Process msedge -ErrorAction SilentlyContinue).Count)
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $web 'prune_edge_profile.ps1')
  $testDir = Join-Path $Workspace 'test'
  $subs = @()
  if (Test-Path $testDir) {
    $subs = Get-ChildItem $testDir -Directory | ForEach-Object { Join-Path $_.FullName 'work' }
  }
  $dirs = @((Join-Path $testDir 'work')) + $subs
  $removed = 0
  foreach ($d in $dirs) {
    if (Test-Path $d) { Remove-Item -Recurse -Force $d -ErrorAction SilentlyContinue; $removed++ }
  }
  Write-Output ("== work dirs removed: " + $removed)
}

switch ($Action) {
  'status' { Show-Status }
  'pages'  { Show-Pages }
  'prune'  { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $web 'prune_edge_profile.ps1') }
  'clean'  { Invoke-Clean }
  default  { Write-Output 'usage: -Action status|pages|prune|clean' }
}
