# SPDX-License-Identifier: AGPL-3.0-or-later
# Proves that the Windows zip works. It extracts the zip into a scratch folder, starts the exe on a free port with
# Python removed from PATH, and checks what a streamer would see. It never touches real settings.
#   powershell -NoProfile -File packaging\smokeTest.ps1 -Build     build the zip first
#   pwsh -NoProfile -File packaging\smokeTest.ps1                  test dist\plinkathon-v<version>-windows.zip
#   ... -Zip path\to\other.zip                                      test another zip
# Prints one line per check, starting with ok or FAIL, and ends with "smoke ok: ..." or exits with code 1.
param(
  [switch]$Build,
  [string]$Zip = ""
)
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSEdition -eq "Desktop") {
  # 5.1 started from PowerShell 7 or Git Bash inherits a module path it can't load from
  $env:PSModulePath = [System.Environment]::GetEnvironmentVariable("PSModulePath", "Machine")
}

$script:failed = $false
$script:scratch = ""
$script:startedIds = @()
$script:outputFiles = @()

function check {
  param([string]$name, [bool]$passed, [string]$detail = "")
  if ($passed) { Write-Host "ok $name"; return }
  $script:failed = $true
  Write-Host "FAIL ${name}: $detail"
}

function isBelow {
  param([string]$path, [string]$root)
  if (-not $path) { return $false }
  $full = [System.IO.Path]::GetFullPath($path)
  return $full.StartsWith($root.TrimEnd("\") + "\", [System.StringComparison]::OrdinalIgnoreCase)
}

function getFreePort {
  $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)
  $listener.Start()
  $port = $listener.LocalEndpoint.Port
  $listener.Stop()
  return $port
}

function cleanPath {
  $keep = @()
  foreach ($folder in ($env:PATH -split ";")) {
    if ($folder -eq "") { continue }
    $holdsPython = $false
    try {
      $holdsPython = (Test-Path -LiteralPath (Join-Path $folder "python.exe")) -or (Test-Path -LiteralPath (Join-Path $folder "py.exe"))
    } catch { $holdsPython = $false }
    if (-not $holdsPython) { $keep += $folder }
  }
  return ($keep -join ";")
}

function setEnvironment {
  param([hashtable]$values)
  $saved = @{}
  foreach ($name in $values.Keys) {
    $saved[$name] = [System.Environment]::GetEnvironmentVariable($name, "Process")
    [System.Environment]::SetEnvironmentVariable($name, $values[$name], "Process")
  }
  return $saved
}

function childEnvironment {
  param([hashtable]$variables)
  $values = @{
    PLINKATHON_OPEN_BROWSER = "0"
    PLINKATHON_HOST = $null
    PYTHONHOME = $null
    PYTHONPATH = $null
    PATH = (cleanPath)
  }
  foreach ($name in $variables.Keys) { $values[$name] = $variables[$name] }
  return $values
}

function startExe {
  param([string]$exe, [string]$startFolder, [hashtable]$variables, [string]$label)
  # The guard: the exe may only ever see scratch folders as its data location
  if (-not (isBelow $variables["LOCALAPPDATA"] $script:scratch)) { throw "startExe: LOCALAPPDATA is not below the scratch folder" }
  if ($variables["PLINKATHON_DATA"] -and -not (isBelow $variables["PLINKATHON_DATA"] $script:scratch)) { throw "startExe: PLINKATHON_DATA is not below the scratch folder" }
  $logs = Join-Path $script:scratch "logs"
  $out = Join-Path $logs "$label.out.txt"
  $err = Join-Path $logs "$label.err.txt"
  $script:outputFiles += $out, $err
  $saved = setEnvironment (childEnvironment $variables)
  try {
    $process = Start-Process -FilePath $exe -WorkingDirectory $startFolder -NoNewWindow -PassThru `
      -RedirectStandardInput (Join-Path $logs "empty.txt") -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $process.Handle  # without this, 5.1 leaves ExitCode empty
  } finally {
    $null = setEnvironment $saved
  }
  $script:startedIds += $process.Id
  return $process
}

function stopExe {
  param($process)
  if ($null -eq $process) { return }
  if (-not $process.HasExited) {
    Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
    $null = $process.WaitForExit(10000)
  }
}

function getStatus {
  param([string]$url, [hashtable]$headers = @{})
  try {
    $response = Invoke-WebRequest -Uri $url -Headers $headers -UseBasicParsing -TimeoutSec 10
    return [int]$response.StatusCode
  } catch {
    $failure = $_.Exception.Response
    if ($null -eq $failure) { return 0 }
    return [int]$failure.StatusCode
  }
}

function getText {
  param([string]$url)
  return (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10).Content
}

function waitForHealth {
  param([int]$port, $process)
  $deadline = (Get-Date).AddSeconds(30)
  while ((Get-Date) -lt $deadline) {
    if ($process.HasExited) { return $false }
    if ((getStatus "http://127.0.0.1:$port/api/health") -eq 200) { return $true }
    Start-Sleep -Milliseconds 500
  }
  return $false
}

function readVersion {
  param([string]$repo)
  $text = [System.IO.File]::ReadAllText((Join-Path $repo "plinkathon\__init__.py"))
  return [regex]::Match($text, '__version__\s*=\s*"([^"]+)"').Groups[1].Value
}

function gitText {
  param([string]$repo, [string[]]$arguments)
  $text = (& git -C $repo @arguments | Out-String).Trim()
  if ($LASTEXITCODE -ne 0) { throw "git $($arguments -join ' ') failed" }
  return $text
}

function buildZip {
  param([string]$repo)
  $hostExe = (Get-Process -Id $PID).Path
  & $hostExe -NoProfile -File (Join-Path $repo "packaging\build.ps1") | Out-Host
  if ($LASTEXITCODE -ne 0) { throw "build.ps1 failed with exit code $LASTEXITCODE" }
}

function extractZip {
  param([string]$zip)
  $app = Join-Path $script:scratch "app"
  Expand-Archive -LiteralPath $zip -DestinationPath $app -Force
  $folders = @(Get-ChildItem -LiteralPath $app -Directory)
  check "zip has one top folder" ($folders.Count -eq 1 -and @(Get-ChildItem -LiteralPath $app -File).Count -eq 0) "found $($folders.Count) folders"
  return $folders[0].FullName
}

function checkFirstStart {
  param([string]$exeFolder, [string]$version)
  $port = getFreePort
  $dataFolder = Join-Path $script:scratch "data1"
  $startFolder = Join-Path $script:scratch "start"
  $variables = @{ PLINKATHON_PORT = "$port"; PLINKATHON_DATA = $dataFolder; LOCALAPPDATA = (Join-Path $script:scratch "local") }
  $process = startExe (Join-Path $exeFolder "plinkathon.exe") $startFolder $variables "first"
  try {
    $isUp = waitForHealth $port $process
    check "exe starts and answers /api/health without Python on PATH" $isUp "no answer within 30 seconds"
    if (-not $isUp) { return }
    $base = "http://127.0.0.1:$port"
    $health = (getText "$base/api/health") | ConvertFrom-Json
    check "health says ok and version $version" ($health.ok -eq $true -and $health.version -eq $version) "got ok=$($health.ok) version=$($health.version)"
    check "/overlay holds the board" ((getText "$base/overlay") -match 'id="board"') "id=board missing"
    check "/static/overlay.js holds the tuning constants" ((getText "$base/static/overlay.js") -match "const tuning") "const tuning missing"
    check "/themes/neon.css is served" ((getStatus "$base/themes/neon.css") -eq 200) "not 200"
    check "settings.json is in the scratch data folder" (Test-Path -LiteralPath (Join-Path $dataFolder "settings.json")) "missing"
    $isQuiet = (@(Get-ChildItem -Force -LiteralPath $startFolder).Count -eq 0) -and -not (Test-Path -LiteralPath (Join-Path $exeFolder "data"))
    check "start folder empty and no data folder next to the exe" $isQuiet "something was written"
  } finally {
    stopExe $process
  }
}

function showOutputs {
  foreach ($file in $script:outputFiles) {
    if (-not (Test-Path -LiteralPath $file)) { continue }
    $lines = @(Get-Content -LiteralPath $file -Tail 40)
    if ($lines.Count -eq 0) { continue }
    Write-Host "--- $(Split-Path $file -Leaf)"
    $lines | ForEach-Object { Write-Host $_ }
  }
}

function cleanUp {
  foreach ($id in $script:startedIds) {
    $left = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($left -and (isBelow $left.Path $script:scratch)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
  }
  if (-not $script:scratch -or -not (Test-Path -LiteralPath $script:scratch)) { return }
  for ($attempt = 0; $attempt -lt 5; $attempt++) {
    try { Remove-Item -LiteralPath $script:scratch -Recurse -Force; return } catch { Start-Sleep -Seconds 1 }
  }
  Write-Host "warning: could not remove the scratch folder"
}

function runSmoke {
  $repo = Split-Path -Parent $PSScriptRoot
  $version = readVersion $repo
  if ($Build) { buildZip $repo }
  if (-not $Zip) { $Zip = Join-Path $repo "dist\plinkathon-v$version-windows.zip" }
  if (-not (Test-Path -LiteralPath $Zip)) { throw "No zip at $Zip. Run with -Build." }
  $zipPath = (Resolve-Path -LiteralPath $Zip).Path
  $script:scratch = Join-Path ([System.IO.Path]::GetTempPath()) ("plinkathon-smoke-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
  New-Item -ItemType Directory -Force -Path (Join-Path $script:scratch "logs"), (Join-Path $script:scratch "start") | Out-Null
  [System.IO.File]::WriteAllText((Join-Path $script:scratch "logs\empty.txt"), "")
  try {
    $exeFolder = extractZip $zipPath
    checkFirstStart $exeFolder $version
  } finally {
    if ($script:failed) { showOutputs }
    cleanUp
  }
  if ($script:failed) { exit 1 }
  Write-Host "smoke ok: $(Split-Path $zipPath -Leaf), commit $(gitText $repo @('rev-parse', '--short', 'HEAD'))"
}

runSmoke
