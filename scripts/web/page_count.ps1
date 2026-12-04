# Page/word count for one or more docx via Word COM
# Usage: powershell ... -File page_count.ps1 -ListFile paths.txt   (one docx path per line)
param(
  [string]$InputPath,
  [string]$ListFile,
  [string]$WorkDir = $env:TEMP
)
$ErrorActionPreference = 'Stop'
$paths = @()
if ($ListFile -and (Test-Path $ListFile)) { $paths = Get-Content -LiteralPath $ListFile -Encoding UTF8 | Where-Object { $_.Trim() } }
if ($InputPath) { $paths += $InputPath }
if (-not $paths) { '[]'; exit 0 }

$results = @()
try {
  $word = New-Object -ComObject Word.Application
  $word.Visible = $false
  $word.DisplayAlerts = 0
  foreach ($p in $paths) {
    $p = $p.Trim()
    if (-not (Test-Path $p)) { $results += [pscustomobject]@{ path=$p; pages=$null; error='not found' }; continue }
    $done = $false
    for ($try = 1; $try -le 3 -and -not $done; $try++) {
      try {
        $doc = $word.Documents.Open($p, $false, $true)
        $results += [pscustomobject]@{ path=$p; pages=$doc.ComputeStatistics(2); words=$doc.ComputeStatistics(0); backend='word' }
        $doc.Close($false)
        $done = $true
      } catch {
        Start-Sleep -Milliseconds 800
        if ($try -eq 3) { $results += [pscustomobject]@{ path=$p; pages=$null; error=$_.Exception.Message } }
      }
    }
  }
  $word.Quit()
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
} catch {
  foreach ($p in $paths) { $results += [pscustomobject]@{ path=$p; pages=$null; error='word unavailable' } }
}
ConvertTo-Json -InputObject @($results) -Compress
