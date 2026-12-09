# SPDX-License-Identifier: AGPL-3.0-or-later
# Builds dist\plinkathon-v<version>-windows.zip from this checkout. Works in Windows PowerShell 5.1 and PowerShell 7.
#   powershell -NoProfile -File packaging\build.ps1
# Needs Python 3.13 (py -3.13) and git. The last line it prints is the path of the zip.
# The build tools live in build\venv and are never part of the app. Only folders under build\ that it made are removed.
param()
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSEdition -eq "Desktop") {
  # 5.1 started from PowerShell 7 or Git Bash inherits a module path it can't load from
  $env:PSModulePath = [System.Environment]::GetEnvironmentVariable("PSModulePath", "Machine")
}

$lockMarker = "# build tools, not in the zip"

function runChecked {
  param([string]$command, [string[]]$arguments)
  & $command @arguments | Out-Host
  if ($LASTEXITCODE -ne 0) { throw "$command failed with exit code $LASTEXITCODE" }
}

function writeText {
  param([string]$path, [string]$text)
  $utf8 = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllText($path, $text, $utf8)
}

function readAppInfo {
  param([string]$repo)
  $text = [System.IO.File]::ReadAllText((Join-Path $repo "plinkathon\__init__.py"))
  $version = [regex]::Match($text, '__version__\s*=\s*"([^"]+)"').Groups[1].Value
  $sourceUrl = [regex]::Match($text, 'sourceUrl\s*=\s*"([^"]+)"').Groups[1].Value
  if (-not $version -or -not $sourceUrl) { throw "Could not read __version__ and sourceUrl from plinkathon\__init__.py" }
  return @{ version = $version; sourceUrl = $sourceUrl.TrimEnd("/"); name = "plinkathon-v$version-windows" }
}

function removeBuildFolder {
  param([string]$repo, [string]$path)
  $buildRoot = (Join-Path $repo "build") + "\"
  if (-not $path.StartsWith($buildRoot)) { throw "Refusing to remove a folder outside build\: $path" }
  if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}

function prepareVenv {
  param([string]$repo)
  $venv = Join-Path $repo "build\venv"
  $python = Join-Path $venv "Scripts\python.exe"
  $stamp = Join-Path $venv "lock.sha256"
  $lock = Join-Path $repo "packaging\requirements.lock"
  $hash = (Get-FileHash -Algorithm SHA256 -Path $lock).Hash
  $isCurrent = (Test-Path -LiteralPath $stamp) -and (Test-Path -LiteralPath $python)
  if ($isCurrent -and ([System.IO.File]::ReadAllText($stamp).Trim() -eq $hash)) { return $python }
  runChecked "py" @("-3.13", "-m", "venv", "--clear", $venv)
  runChecked $python @("-m", "pip", "install", "--disable-pip-version-check", "-q", "--no-deps", "-r", $lock)
  runChecked $python @("-m", "pip", "check")
  writeText $stamp $hash
  return $python
}

function buildExe {
  param([string]$repo, [string]$python)
  $spec = Join-Path $repo "packaging\plinkathon.spec"
  Push-Location $repo
  try {
    runChecked $python @("-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
      "--distpath", (Join-Path $repo "build\dist"), "--workpath", (Join-Path $repo "build\work"), $spec)
  } finally {
    Pop-Location
  }
}

function makeStage {
  param([string]$repo, [hashtable]$info)
  $stage = Join-Path $repo "build\stage\$($info.name)"
  removeBuildFolder $repo $stage
  New-Item -ItemType Directory -Force -Path (Split-Path $stage) | Out-Null
  Copy-Item -Recurse -LiteralPath (Join-Path $repo "build\dist\plinkathon") -Destination $stage
  return $stage
}

function makeZip {
  param([string]$repo, [hashtable]$info, [string]$stage)
  $dist = Join-Path $repo "dist"
  New-Item -ItemType Directory -Force -Path $dist | Out-Null
  $zip = Join-Path $dist "$($info.name).zip"
  if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
  Compress-Archive -Path $stage -DestinationPath $zip -Force
  $hash = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLower()
  writeText (Join-Path $dist "SHA256SUMS") "$hash  $($info.name).zip`n"
  return $zip
}

function runBuild {
  $repo = Split-Path -Parent $PSScriptRoot
  $info = readAppInfo $repo
  $python = prepareVenv $repo
  buildExe $repo $python
  $stage = makeStage $repo $info
  $zip = makeZip $repo $info $stage
  Write-Host $zip
}

runBuild
