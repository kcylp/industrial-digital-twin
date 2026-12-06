param([string]$Project = '')
if (-not $Project) { $Project = (Get-Location).Path }
$rows = New-Object System.Collections.ArrayList
function Add-Row($item, $status, $detail) { [void]$rows.Add([pscustomobject]@{ Item = $item; Status = $status; Detail = $detail }) }
function Find-App($name) {
  Get-Command $name -CommandType Application -ErrorAction SilentlyContinue |
    Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
}
function Check-Cli($item, $name, $verArg) {
  $c = Find-App $name
  if (-not $c) { Add-Row $item 'MISSING' ''; return }
  $v = (& $c.Source $verArg 2>&1 | Select-Object -First 1 | Out-String).Trim()
  Add-Row $item 'OK' ($v + '  <' + $c.Source + '>')
}
Check-Cli 'node' 'node' '-v'
Check-Cli 'npm' 'npm' '-v'
Check-Cli 'py launcher' 'py' '--version'
Check-Cli 'git' 'git' '--version'
Check-Cli 'uv' 'uv' '--version'
Check-Cli 'uvx' 'uvx' '--version'
Check-Cli 'gltf-transform' 'gltf-transform' '--version'

$cands = @()
$p = Find-App 'blender'; if ($p) { $cands += $p.Source }
$roots = @((Join-Path $env:ProgramFiles 'Blender Foundation'),
           (Join-Path $env:LOCALAPPDATA 'Programs\Blender Foundation'),
           'C:\Program Files (x86)\Steam\steamapps\common\Blender')
foreach ($r in $roots) {
  if (Test-Path $r) { $cands += @(Get-ChildItem $r -Recurse -Depth 2 -Filter blender.exe -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) }
}
$cands = @($cands | Where-Object { $_ } | Select-Object -Unique)
$b52 = $null
foreach ($b in $cands) {
  $line = (& $b --version 2>$null | Select-Object -First 1 | Out-String).Trim()
  if ($line -match 'Blender\s+(\d+)\.(\d+)\.(\d+)') {
    $is52 = ($Matches[1] -eq '5' -and $Matches[2] -eq '2')
    if ($is52 -and -not $b52) { $b52 = $b }
    $st = 'OTHER'; if ($is52) { $st = 'OK' }
    Add-Row 'blender' $st ($line + '  <' + $b + '>')
  }
}
if ($cands.Count -eq 0) { Add-Row 'blender 5.2' 'MISSING' 'no blender.exe on PATH or in common folders' }
elseif (-not $b52) { Add-Row 'blender 5.2' 'MISSING' 'found Blender but not 5.2.x' }

$bcfg = Join-Path $env:APPDATA 'Blender Foundation\Blender\5.2'
$bw = Get-ChildItem (Join-Path $bcfg 'extensions') -Recurse -Depth 2 -Directory -Filter 'blenderwright' -ErrorAction SilentlyContinue | Select-Object -First 1
if ($bw) { Add-Row 'blenderwright addon' 'OK' $bw.FullName } else { Add-Row 'blenderwright addon' 'MISSING' (Join-Path $bcfg 'extensions') }
$listen = Get-NetTCPConnection -LocalPort 9876 -State Listen -ErrorAction SilentlyContinue
if ($listen) { Add-Row 'port 9876' 'LISTEN' 'add-on server is running' } else { Add-Row 'port 9876' 'NOT-LISTENING' 'click Start Server in Blender N-panel' }

$dshHome = $env:DSH_HOME; if (-not $dshHome) { $dshHome = Join-Path $env:USERPROFILE '.dsh' }
$files = @((Join-Path $dshHome 'cordis.patch.yml'))
$files += @(Get-ChildItem (Join-Path $dshHome 'profiles') -Recurse -Depth 1 -Filter 'cordis.patch.yml' -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
$files += @((Join-Path $env:USERPROFILE '.workbuddy\mcp.json'))
foreach ($f in $files) {
  if (-not (Test-Path $f)) { Add-Row 'mcp config' 'ABSENT' $f; continue }
  $t = [IO.File]::ReadAllText($f)
  $hits = @('blenderwright','mcp-for-blender','mcp-three','@playwright/mcp') | Where-Object { $t.Contains($_) }
  Add-Row 'mcp config' 'FOUND' ($f + '  has: ' + ($hits -join ','))
}
$rows | Format-Table -AutoSize -Wrap | Out-String -Width 220
