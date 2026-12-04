# One-command build for ml-lab-report (ASCII only)
# Usage:
#   powershell -ExecutionPolicy Bypass -File build.ps1 -Template "test\实验2\.._模板.docx" ^
#       -Ref "test\机器学习_实验2_实验报告.docx" -Plan "test\实验2\work\analysis_texts.py" ^
#       -Work "test\实验2\work" -NbMap "work\nb_a1.json=work\map_a1.json","work\nb_a2.json=work\map_a2.json"
param(
  [string]$Template,
  [string]$Ref,
  [string]$Plan,
  [string]$Work,
  [string]$Pairs,   # "nb1=map1;nb2=map2"
  [string]$Out,
  [string]$Python,
  [switch]$Keep,
  [switch]$DryRun,
  [switch]$AckDiff,  # pass only after user confirmed the preflight diff list
  [switch]$ShowConfig # print resolved node / edge settings from config.json, then exit
)
$ErrorActionPreference = 'Stop'
$web = Split-Path -Parent $MyInvocation.MyCommand.Path
$skillRoot = Split-Path -Parent $web
$cfgRoot = Split-Path -Parent $skillRoot   # scripts -> skill root
$cfgPath = Join-Path $cfgRoot 'config.json'
$cfg = $null
if (Test-Path $cfgPath) { try { $cfg = Get-Content $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $cfg = $null } }
$py  = if ($Python) { $Python } elseif ($env:ML_PYTHON) { $env:ML_PYTHON } else { 'python' }
$node = if ($env:ML_NODE) { $env:ML_NODE } elseif ($cfg -and $cfg.node) { $cfg.node } else { 'node' }
$port = if ($env:MLREPORT_EDGE_PORT) { [int]$env:MLREPORT_EDGE_PORT } elseif ($cfg -and $cfg.edge_port) { [int]$cfg.edge_port } else { 9222 }
$edgeExe = if ($env:MLREPORT_EDGE_EXE) { $env:MLREPORT_EDGE_EXE } elseif ($cfg -and $cfg.edge_exe) { $cfg.edge_exe } else { 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' }
$prof = if ($env:MLREPORT_EDGE_PROFILE) { $env:MLREPORT_EDGE_PROFILE } elseif ($cfg -and $cfg.edge_profile) { $cfg.edge_profile } else { 'E:\edgeprof-ml-report' }
$base = 'http://127.0.0.1:' + $port
$root = (Get-Location).Path

if ($ShowConfig) {
  Write-Output ('config=' + $cfgPath + ' exists=' + (Test-Path $cfgPath))
  Write-Output ('node=' + $node)
  Write-Output ('port=' + $port)
  Write-Output ('edge_exe=' + $edgeExe)
  Write-Output ('edge_profile=' + $prof)
  exit 0
}

if (-not $Template -or -not $Ref -or -not $Plan -or -not $Work -or -not $Pairs) {
  throw 'missing required parameters: -Template -Ref -Plan -Work -Pairs'
}

function Run($exe, $argv, $label) {
  Write-Output ("[step] " + $label)
  if ($DryRun) { Write-Output ("   " + $exe + " " + ($argv -join " ")); return }
  & $exe @argv
  if ($LASTEXITCODE -ne 0) { throw ("step failed: " + $label) }
}

# output path must be explicit (this script is ASCII-only, cannot build CJK names)
if (-not $Out) { throw 'pass -Out explicitly, e.g. -Out "test/exp2/xxx.docx"' }
$code   = Join-Path $Work 'code.docx'
$draft  = Join-Path $Work 'draft.docx'
$blocks = Join-Path $Work 'blocks'
$tables = Join-Path $Work 'tables.json'

# 0) preflight gate: any diff -> PAUSE, nothing written (exit 4)
$expWord = [string][char]0x5B9E + [char]0x9A8C   # ASCII-only source: build 'shi yan' at runtime
if ($Out -notmatch ($expWord + '(\d+)')) { throw 'cannot parse exp number from -Out path' }
$pfExp  = [int]$Matches[1]
$pfRoot = Split-Path -Parent (Split-Path -Parent $Out)
$pfArgv = @((Join-Path $web 'preflight.py'), '--root', $pfRoot, '--exp', "$pfExp")
if ($AckDiff) { $pfArgv += '--ack-diff' }
Write-Output '[step] preflight'
if ($DryRun) {
  Write-Output ('   ' + $py + ' ' + ($pfArgv -join ' '))
} else {
  & $py @pfArgv
  $pfRc = $LASTEXITCODE
  if ($pfRc -eq 2) {
    Write-Output '[gate] preflight=2: prerequisite MISSING, nothing written. Fix the files, then rerun.'
    exit 4
  }
  if ($pfRc -ne 0) {
    Write-Output ("[gate] preflight=$pfRc : DIFF found, PAUSED. Show the list to the user; rerun with -AckDiff only after an explicit answer. Nothing written.")
    exit 4
  }
}

# 1) fill code + results
$argv = @((Join-Path $web 'fill_code.py'), '--template', $Template, '--ref', $Ref, '--out', $code)
foreach ($pair in ($Pairs -split ';')) {
  if (-not $pair.Trim()) { continue }
  $p = $pair.Split('=')
  $argv += @('--nb', $p[0].Trim(), '--map', $p[1].Trim())
}
Run $py $argv 'fill_code'

# 2) blocks (only when tables exist)
if (Test-Path (Join-Path $root $tables)) {
  Run $py @((Join-Path $web 'gen_blocks.py'), '--tables', $tables, '--outdir', $blocks) 'gen_blocks'
  $pathsFile = Join-Path $blocks 'tables_paths.json'
  $items = if ($DryRun) { @(@{ html = 'blocks/x.html'; png = 'blocks/x.png' }) } else { Get-Content $pathsFile -Raw -Encoding UTF8 | ConvertFrom-Json }
  if (-not $DryRun) {
    try { $null = Invoke-RestMethod -Uri ($base + '/json/version') -TimeoutSec 2 }
    catch {
      $flags = ('--remote-debugging-port=' + $port + ' --user-data-dir="' + $prof + '" --no-first-run --no-default-browser-check --disable-component-update --disable-background-networking --disk-cache-size=1048576 --media-cache-size=1')
      $null = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = ('"' + $edgeExe + '" ' + $flags) }
      for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Milliseconds 700; try { $null = Invoke-RestMethod -Uri ($base + '/json/version') -TimeoutSec 2; break } catch {} }
    }
  }
  foreach ($it in $items) {
    Run $node @((Join-Path $web 'cdp2.js'), 'html2png', $it.html, $it.png, '1100', '2') ('html2png ' + (Split-Path -Leaf $it.png))
  }
  Run $py @((Join-Path $web 'fill_tables.py'), '--doc', $code, '--ref', $Ref, '--tables', $pathsFile, '--out', $draft) 'fill_tables'
} else {
  Write-Output '[step] no table blocks, copy code.docx -> draft.docx'
  if (-not $DryRun) { Copy-Item $code $draft -Force }
}

# 3) analyses
Run $py @((Join-Path $skillRoot 'fill.py'), '--input', $draft, '--plan', $Plan, '--out', $Out, '--summary') 'fill analyses'

# 4) checks
Run $py @((Join-Path $web 'cmp_slots.py'), '--a', $Out, '--b', $Ref) 'cmp_slots'
Run $py @((Join-Path $web 'img_size_check.py'), $Out) 'img_size'
Run $py @((Join-Path $web 'consistency_check.py'), '--doc', $Out) 'consistency'

# 5) cleanup
if (-not $Keep) {
  Remove-Item $code, $draft, $tables -ErrorAction SilentlyContinue
  Remove-Item $blocks -Recurse -Force -ErrorAction SilentlyContinue
  Remove-Item (Join-Path $Work 'imgs') -Recurse -Force -ErrorAction SilentlyContinue
  Write-Output '[step] intermediates removed (nb/map/plan kept)'
}
Write-Output ('DONE: ' + $Out)
