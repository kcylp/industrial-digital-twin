# twin-render-check.ps1  -- read-only hardware check before offline rendering (PS 5.1 / 7)
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File .\twin-render-check.ps1 [-Blender <path-to-blender.exe>] [-Project <dir>]
param([string]$Blender = '', [string]$Project = '')
if (-not $Project) { $Project = (Get-Location).Path }
$res = [ordered]@{ gpus = @(); ramGB = 0; cpu = ''; threads = 0; diskFreeGB = 0; blender = ''; backend = 'unknown'; tier = ''; notes = @() }

# GPUs: registry qwMemorySize is 64-bit (Win32_VideoController.AdapterRAM caps at 4 GB and is wrong for big cards)
$cls = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
Get-ChildItem $cls -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -match '^\d{4}$' } | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  if (-not $p.DriverDesc) { return }
  $mem = $p.'HardwareInformation.qwMemorySize'
  if (-not $mem) { $mem = $p.'HardwareInformation.MemorySize' }
  if ($mem -is [byte[]]) { $mem = [BitConverter]::ToUInt64(($mem + (New-Object byte[] 8))[0..7], 0) }
  $vram = 0; if ($mem) { $vram = [math]::Round([double]$mem / 1GB, 1) }
  $drv = [string]$p.DriverVersion; $nv = ''
  if ($p.DriverDesc -match 'NVIDIA' -and $drv -match '\.(\d+)\.(\d+)$') {
    $d = ($Matches[1] + $Matches[2]); $d = $d.Substring($d.Length - 5); $nv = $d.Substring(0, 3) + '.' + $d.Substring(3)
  }
  if ($p.DriverDesc -match 'Virtual|Basic Display|Remote|Parsec|GameViewer|Mirage') { return }
  $res.gpus += [pscustomobject]@{ name = $p.DriverDesc; vramGB = $vram; driver = $drv; nvidiaDriver = $nv }
}
$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($smi) {
  & $smi.Source --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits 2>$null | ForEach-Object {
    $f = $_.Split(',') | ForEach-Object { $_.Trim() }
    foreach ($g in $res.gpus) { if ($g.name -eq $f[0]) { $g.vramGB = [math]::Round([double]$f[1] / 1024, 1); $g.nvidiaDriver = $f[2] } }
  }
}
$cs = Get-CimInstance Win32_ComputerSystem; $res.ramGB = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)
$cp = Get-CimInstance Win32_Processor | Select-Object -First 1; $res.cpu = $cp.Name.Trim(); $res.threads = $cp.NumberOfLogicalProcessors
$drive = (Get-Item $Project).PSDrive.Name; $res.diskFreeGB = [math]::Round((Get-PSDrive $drive).Free / 1GB, 1)

# Blender 5.2 + which Cycles backend really works (the only reliable test)
if (-not $Blender) {
  $c = Get-Command blender -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
  if ($c) { $Blender = $c.Source } else {
    $Blender = @(Get-ChildItem (Join-Path $env:ProgramFiles 'Blender Foundation') -Recurse -Depth 2 -Filter blender.exe -ErrorAction SilentlyContinue |
      Where-Object { $_.FullName -match 'Blender 5\.2' } | Select-Object -First 1 | ForEach-Object { $_.FullName })[0]
  }
}
if ($Blender -and (Test-Path $Blender)) {
  $res.blender = ((& $Blender --version 2>$null | Select-Object -First 1) | Out-String).Trim()
  $probe = Join-Path $env:TEMP 'twin_probe_device.py'
  $py = "import bpy`nprefs=bpy.context.preferences.addons['cycles'].preferences`nfound=[]`nfor t in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):`n    try: prefs.compute_device_type=t`n    except TypeError: continue`n    prefs.refresh_devices()`n    g=[d.name for d in prefs.devices if d.type==t]`n    if g: found.append(t+':'+'|'.join(g))`nprint('TWIN_BACKENDS '+(';'.join(found) if found else 'CPU'))"
  [IO.File]::WriteAllText($probe, $py)
  $line = & $Blender -b --factory-startup --python $probe 2>$null | Where-Object { $_ -like 'TWIN_BACKENDS*' } | Select-Object -First 1
  if ($line) { $res.backend = $line.Substring(14) }
  Remove-Item $probe -ErrorAction SilentlyContinue
} else { $res.notes += 'Blender 5.2 not found: offline rendering impossible until installed' }

# tier verdict (thresholds documented in the skill, chapter R)
$gpuOK = $res.backend -ne 'CPU' -and $res.backend -ne 'unknown'
$best = ($res.gpus | Sort-Object vramGB -Descending | Select-Object -First 1)
$vram = 0; if ($best) { $vram = $best.vramGB }
foreach ($g in $res.gpus) {
  if ($g.nvidiaDriver -and [double]$g.nvidiaDriver -lt 575) { $res.notes += ('NVIDIA driver ' + $g.nvidiaDriver + ' < 575: OptiX disabled in Blender 5.2, update driver') }
}
if ($res.backend -match '^HIP' -and $res.gpus.name -match 'RX 6\d\d\d|680M|660M') { $res.notes += 'AMD RDNA2: OIDN denoise runs on CPU in Blender 5.2 (slower, same quality)' }
if (-not $res.blender -or $res.ramGB -lt 8 -or $res.diskFreeGB -lt 5) { $res.tier = 'D' }
elseif (-not $gpuOK) { $res.tier = 'C' }
elseif ($vram -ge 12 -and $res.ramGB -ge 32) { $res.tier = 'A' }
else { $res.tier = 'B' }
if ($res.ramGB -lt 16) { $res.notes += 'RAM < 16 GB: large scenes may fail to load; use Simplify > Texture Resolution 50%' }
if ($res.diskFreeGB -lt 50) { $res.notes += ('disk free ' + $res.diskFreeGB + ' GB: enough for stills; animations/EXR need 50 GB+') }
$desc = @{ A = 'FULL: all presets incl. hero 4K stills, panoramas, animation'; B = 'GOOD: standard presets; hero/4K/animation decided by benchmark';
           C = 'CPU ONLY: stills work, time from benchmark; animation usually impractical'; D = 'NOT READY: no offline render; deliver realtime (R2) screenshots instead' }
"GPU      : " + (($res.gpus | ForEach-Object { $_.name + ' ' + $_.vramGB + 'GB drv ' + $_.driver + $(if ($_.nvidiaDriver) { ' (' + $_.nvidiaDriver + ')' }) }) -join ' ; ')
"Backend  : " + $res.backend
"RAM      : " + $res.ramGB + ' GB   CPU: ' + $res.cpu + ' (' + $res.threads + ' threads)'
"Disk free: " + $res.diskFreeGB + ' GB   Blender: ' + $res.blender
foreach ($n in $res.notes) { "NOTE     : " + $n }
"TIER     : " + $res.tier + ' = ' + $desc[$res.tier]
$res | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $Project 'render-hardware.json')
"WROTE    : " + (Join-Path $Project 'render-hardware.json')
