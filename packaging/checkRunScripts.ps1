# SPDX-License-Identifier: AGPL-3.0-or-later
# Checks that run.ps1 and run.bat start Plinkathon from a fresh clone, in the shell that runs this script.
#   powershell -NoProfile -File packaging\checkRunScripts.ps1     Windows PowerShell 5.1
#   pwsh -NoProfile -File packaging\checkRunScripts.ps1            PowerShell 7
# Each script gets its own clone of HEAD in a scratch folder under TEMP, with no .venv, and is started from another
# folder with the shell's default execution policy. The first start makes .venv and installs packages, so it takes a while.
# Prints one result line, or the script's output and exit code 1. It never reads or writes this repo's data or .venv.
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSEdition -eq "Desktop") {
  # 5.1 started from PowerShell 7 or Git Bash inherits a module path it can't load from
  $env:PSModulePath = [System.Environment]::GetEnvironmentVariable("PSModulePath", "Machine")
}

$script:scratch = ""

function getFreePort {
  $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)
  $listener.Start()
  $port = $listener.LocalEndpoint.Port
  $listener.Stop()
  return $port
}

function gitText {
  param([string[]]$arguments)
  $text = (& git @arguments | Out-String).Trim()
  if ($LASTEXITCODE -ne 0) { throw "git $($arguments -join ' ') failed" }
  return $text
}

function getStatus {
  param([string]$url)
  try {
    return [int](Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10).StatusCode
  } catch {
    return 0
  }
}

function setEnvironment {
  param([hashtable]$values)
  $saved = @{}
  foreach ($name in $values.Keys) {
    $saved[$name] = [System.Environment]::GetEnvironmentVariable($name, "Process")
    # PowerShell 7 hands on $null as an empty text, and .NET 9 and later then keep the variable instead of removing it
    $value = if ($null -eq $values[$name]) { [NullString]::Value } else { $values[$name] }
    [System.Environment]::SetEnvironmentVariable($name, $value, "Process")
  }
  return $saved
}

function makeClone {
  param([string]$repo, [string]$commit, [string]$clone)
  & git clone --quiet --no-checkout $repo $clone
  if ($LASTEXITCODE -ne 0) { throw "git clone failed" }
  & git -C $clone -c advice.detachedHead=false checkout --quiet $commit
  if ($LASTEXITCODE -ne 0) { throw "git checkout $commit failed" }
}

function startScript {
  param([string]$name, [string]$clone, [string]$startFolder, [string]$logs, [int]$port)
  # What a streamer's own shell would not have: no data folder override, no active environment, no leftover port
  $values = @{
    PLINKATHON_DATA = $null; VIRTUAL_ENV = $null; PYTHONHOME = $null; PYTHONPATH = $null
    PLINKATHON_HOST = $null; PLINKATHON_PORT = $null; PLINKATHON_OPEN_BROWSER = $null
  }
  if ($name -eq "run.bat") {
    # run.bat has no switches, so the port and the browser come from the environment
    $values["PLINKATHON_PORT"] = "$port"
    $values["PLINKATHON_OPEN_BROWSER"] = "0"
    $program = $env:ComSpec
    $arguments = "/c `"`"$clone\run.bat`"`""
  } else {
    $program = (Get-Process -Id $PID).Path
    $arguments = "-NoProfile -File `"$clone\run.ps1`" -NoBrowser -Port $port"
  }
  $saved = setEnvironment $values
  try {
    $process = Start-Process -FilePath $program -ArgumentList $arguments -WorkingDirectory $startFolder -NoNewWindow -PassThru `
      -RedirectStandardInput (Join-Path $logs "empty.txt") `
      -RedirectStandardOutput (Join-Path $logs "$name.out.txt") -RedirectStandardError (Join-Path $logs "$name.err.txt")
    $null = $process.Handle  # without this, 5.1 leaves ExitCode empty
  } finally {
    $null = setEnvironment $saved
  }
  return $process
}

function waitForHealth {
  param([int]$port, $process)
  $deadline = (Get-Date).AddSeconds(180)
  while ((Get-Date) -lt $deadline) {
    if ($process.HasExited) { return $false }
    if ((getStatus "http://127.0.0.1:$port/api/health") -eq 200) { return $true }
    Start-Sleep -Milliseconds 500
  }
  return $false
}

function stopTree {
  param($process)
  # Only the process this script started, and its children
  if ($null -eq $process -or $process.HasExited) { return }
  & taskkill /PID $process.Id /T /F | Out-Null
  $null = $process.WaitForExit(15000)
}

function findLeftovers {
  param([string]$clone)
  $prefix = $clone.TrimEnd("\") + "\"
  $found = Get-CimInstance Win32_Process | Where-Object {
    $_.ExecutablePath -and $_.ExecutablePath.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)
  }
  return @($found)
}

function findProblems {
  param([string]$clone, [string]$startFolder, $process, [bool]$healthy)
  $problems = @()
  if (-not $healthy) {
    $why = if ($process.HasExited) { "it exited with code $($process.ExitCode)" } else { "it did not answer in 180 seconds" }
    return @("/api/health never answered: $why")
  }
  if (-not (Test-Path -LiteralPath (Join-Path $clone ".venv\Scripts\python.exe"))) { $problems += ".venv was not made in the clone" }
  if (-not (Test-Path -LiteralPath (Join-Path $clone "data\settings.json"))) { $problems += "data\settings.json is not in the clone" }
  if (@(Get-ChildItem -LiteralPath $startFolder -Force).Count -gt 0) { $problems += "the folder it was started from is not empty" }
  return $problems
}

function checkStopped {
  param([string]$clone, [int]$port)
  $problems = @()
  if ((getStatus "http://127.0.0.1:$port/api/health") -eq 200) { $problems += "the server still answers after taskkill" }
  $left = findLeftovers $clone
  foreach ($item in $left) {
    $problems += "process $($item.ProcessId) from the clone is still running"
    & taskkill /PID $item.ProcessId /T /F | Out-Null
  }
  return $problems
}

function showOutput {
  param([string]$logs, [string]$name)
  foreach ($kind in "out", "err") {
    $file = Join-Path $logs "$name.$kind.txt"
    if ((Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).Length -gt 0) {
      Write-Host "--- $name $kind"
      Write-Host ([System.IO.File]::ReadAllText($file))
    }
  }
}

function makeFolders {
  param([string]$startFolder, [string]$logs)
  foreach ($path in $startFolder, $logs) { $null = New-Item -ItemType Directory -Path $path }
  [System.IO.File]::WriteAllText((Join-Path $logs "empty.txt"), "")  # stdin, so pause never waits
}

function checkScript {
  param([string]$name, [string]$repo, [string]$commit)
  $folder = Join-Path $script:scratch ($name -replace "\.", "-")
  $clone = Join-Path $folder "plinkathon clone"
  $startFolder = Join-Path $folder "start here"
  $logs = Join-Path $folder "logs"
  makeFolders $startFolder $logs
  makeClone $repo $commit $clone
  if (Test-Path -LiteralPath (Join-Path $clone ".venv")) { throw "the fresh clone already has a .venv" }
  $port = getFreePort
  $clock = [System.Diagnostics.Stopwatch]::StartNew()
  $process = startScript $name $clone $startFolder $logs $port
  try {
    $healthy = waitForHealth $port $process
    $seconds = [int][math]::Round($clock.Elapsed.TotalSeconds)
    $problems = @(findProblems $clone $startFolder $process $healthy)
  } finally {
    stopTree $process
  }
  $problems += @(checkStopped $clone $port)
  if ($problems.Count -gt 0) {
    Write-Host "FAIL ${name}: $($problems -join '; ')"
    showOutput $logs $name
  }
  return @{ name = $name; seconds = $seconds; failed = ($problems.Count -gt 0) }
}

function removeScratch {
  if (-not $script:scratch) { return }
  $root = [System.IO.Path]::GetFullPath($env:TEMP).TrimEnd("\") + "\"
  if (-not [System.IO.Path]::GetFullPath($script:scratch).StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) { return }
  for ($attempt = 1; $attempt -le 5; $attempt++) {
    try {
      Remove-Item -LiteralPath $script:scratch -Recurse -Force -ErrorAction Stop
      return
    } catch {
      Start-Sleep -Seconds 2
    }
  }
  Write-Host "FAIL could not remove the scratch folder $($script:scratch)"
  $script:cleanupFailed = $true
}

function shellName {
  $edition = if ($PSVersionTable.PSEdition -eq "Desktop") { "Windows PowerShell" } else { "PowerShell" }
  return "$edition $($PSVersionTable.PSVersion)"
}

$script:cleanupFailed = $false
try {
  $repo = gitText @("-C", $PSScriptRoot, "rev-parse", "--show-toplevel")
  $commit = gitText @("-C", $repo, "rev-parse", "HEAD")
  $short = gitText @("-C", $repo, "rev-parse", "--short", "HEAD")
  $script:scratch = Join-Path $env:TEMP ("plinkathon runcheck " + [guid]::NewGuid().ToString("N").Substring(0, 8))
  $null = New-Item -ItemType Directory -Path $script:scratch
  $results = @()
  foreach ($name in "run.ps1", "run.bat") { $results += checkScript $name $repo $commit }
} finally {
  removeScratch
}
if ($script:cleanupFailed -or @($results | Where-Object { $_.failed }).Count -gt 0) { exit 1 }
$parts = $results | ForEach-Object { "$($_.name) ok in $($_.seconds) s" }
Write-Host "$(shellName): $($parts -join ', '), data in the clone, commit $short"
