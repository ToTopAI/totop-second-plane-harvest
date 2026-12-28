param(
  [Parameter(Mandatory=$true)][string[]]$Units,
  [string]$Blender='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe',
  [int]$Threads=10
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$work = Join-Path $root 'work'
$scene = (Resolve-Path -LiteralPath (Join-Path $root '..\巨蛛造型_v12\足节校正_v12.1\05_捕网蛛_v12.1.blend')).Path
$python = Join-Path $PSScriptRoot 'render.py'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS = [string]$Threads
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$jobs = Get-Content -LiteralPath (Join-Path $root 'units.json') -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($unit in $Units) {
  $entry = $jobs.$unit
  if ([string]::IsNullOrEmpty($entry)) {throw "Unknown render segment $unit"}
  $params = $entry.Split(' ',[StringSplitOptions]::RemoveEmptyEntries)
  $log = Join-Path $work "logs\$unit.txt"
  Write-Output ("Processing " + $unit + " " + [datetime]::Now.ToString("o"))
  & $Blender -b --factory-startup --disable-autoexec -t $Threads $scene --python-exit-code 1 -P $python -- @params *> $log
  $result=$LASTEXITCODE
  Get-Content -LiteralPath $log -Tail 9 -Encoding UTF8
  if($result -ne 0){throw "Blender $result on $unit"}
}
