# Prune Edge debug profile: delete regenerable caches, keep Cookies / Local Storage (login state)
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File prune_edge_profile.ps1 [-Profile E:\edgeprof-ml-report]
param([string]$Profile = "")
if (-not $Profile) {
  $Profile = if ($env:MLREPORT_EDGE_PROFILE) { $env:MLREPORT_EDGE_PROFILE } else { "E:\edgeprof-ml-report" }
}

if (Get-Process msedge -ErrorAction SilentlyContinue) {
  Write-Output "ERROR: close Edge first"; exit 1
}
if (-not (Test-Path $Profile)) { Write-Output ("ERROR: not found " + $Profile); exit 1 }

function Get-SizeMB([string]$p) {
  $s = (Get-ChildItem $p -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  if (-not $s) { $s = 0 }
  return [math]::Round($s / 1MB, 1)
}

$before = Get-SizeMB $Profile

$rootJunk = @("component_crx_cache", "ProvenanceData", "ProvenanceDataTensors",
  "Edge Entity Extraction", "Edge Wallet", "Edge Shopping", "Subresource Filter",
  "GPUPersistentCache", "BrowserMetrics", "EdgeLanguageDetectionModel",
  "Speech Recognition", "Crashpad", "ShaderCache")
$defJunk = @("Cache", "Code Cache", "Service Worker", "GPUCache", "ShaderCache", "GrShaderCache",
  "DawnGraphiteCache", "DawnWebGPUCache", "Sessions", "Sessions_Encrypted", "EdgeJourneys",
  "Sync Data", "OptimizationHints")

foreach ($j in $rootJunk) {
  $p = Join-Path $Profile $j
  if (Test-Path $p) { Remove-Item -Recurse -Force $p -ErrorAction SilentlyContinue }
}
foreach ($j in $defJunk) {
  $p = Join-Path $Profile ("Default\" + $j)
  if (Test-Path $p) { Remove-Item -Recurse -Force $p -ErrorAction SilentlyContinue }
}

$after = Get-SizeMB $Profile
$cookies = Test-Path (Join-Path $Profile "Default\Network\Cookies")
Write-Output ("pruned: {0} MB -> {1} MB ; cookies kept = {2}" -f $before, $after, $cookies)
