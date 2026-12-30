# SPDX-License-Identifier: AGPL-3.0-or-later
# Builds dist\plinkathon-v<version>-windows.zip from this checkout. Works in Windows PowerShell 5.1 and PowerShell 7.
#   powershell -NoProfile -File packaging\build.ps1
# Needs Python 3.13 with the py launcher (py -3.13) and git. The last line it prints is the path of the zip.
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

function checkNoticeVersions {
  # The notices name the exact Python and OpenSSL they were reviewed against. A patch update must not ship stale ones.
  param([string]$repo, [string]$python)
  $reported = @(& $python -c "import platform, ssl; print(platform.python_version()); print(ssl.OPENSSL_VERSION.split()[1])")
  if ($LASTEXITCODE -ne 0 -or $reported.Count -ne 2) { throw "could not read the Python and OpenSSL versions from the build venv" }
  $notices = [System.IO.File]::ReadAllText((Join-Path $repo "packaging\nativeNotices.txt"))
  foreach ($name in @("Python $($reported[0].Trim())", "OpenSSL $($reported[1].Trim())")) {
    if (-not [regex]::IsMatch($notices, [regex]::Escape($name) + '(?![\d.]*\d)')) {
      throw "packaging\nativeNotices.txt does not name $name. Review the notices against this runtime, then update the versions in that file."
    }
  }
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

function gitText {
  param([string]$repo, [string[]]$arguments)
  $text = (& git -C $repo @arguments | Out-String).Trim()
  if ($LASTEXITCODE -ne 0) { throw "git $($arguments -join ' ') failed with exit code $LASTEXITCODE" }
  return $text
}

function copyStaticFiles {
  param([string]$repo, [string]$stage)
  Copy-Item -LiteralPath (Join-Path $repo "LICENSE") -Destination (Join-Path $stage "LICENSE")
  Copy-Item -LiteralPath (Join-Path $repo "packaging\startHere.txt") -Destination (Join-Path $stage "START-HERE.txt")
}

function writeSource {
  param([string]$repo, [hashtable]$info, [string]$stage)
  $tag = "v$($info.version)"
  $commit = gitText $repo @("rev-parse", "HEAD")
  $isModified = (gitText $repo @("status", "--porcelain")) -ne ""
  $tags = (gitText $repo @("tag", "--points-at", "HEAD")) -split "\r?\n"
  $lines = @(
    "Plinkathon $tag",
    "License: AGPL-3.0-or-later, see LICENSE",
    "",
    "Project: $($info.sourceUrl)",
    "Tag: $($info.sourceUrl)/tree/$tag",
    "Commit: $commit",
    "Commit page: $($info.sourceUrl)/commit/$commit"
  )
  if ($isModified) {
    $lines += "Working tree: modified. This zip holds changes that are not in that commit."
  } else {
    $lines += "Working tree: clean"
  }
  if ($tags -notcontains $tag) { $lines += "The tag is created when this version is published. Until then, use the commit." }
  writeText (Join-Path $stage "SOURCE.txt") (($lines -join "`n") + "`n")
}

function readShippedPackages {
  param([string]$lock)
  $names = @()
  foreach ($line in [System.IO.File]::ReadAllLines($lock)) {
    if ($line -eq $lockMarker) { break }
    if ($line.Trim() -eq "" -or $line.StartsWith("#")) { continue }
    $names += $line.Split("=")[0].Trim()
  }
  return $names
}

function readNoticeFile {
  param([string]$path)
  return ([System.IO.File]::ReadAllText($path) -replace "`r`n", "`n").TrimEnd()
}

function packageNotices {
  param([string]$repo, [string]$python)
  $names = @(readShippedPackages (Join-Path $repo "packaging\requirements.lock"))
  $output = Join-Path $repo "build\piplicenses.txt"
  $arguments = @("-X", "utf8", "-m", "piplicenses", "--packages") + $names + @(
    "--with-license-files", "--with-notice-files", "--with-urls", "--no-license-path",
    "--format=plain-vertical", "--output-file", $output)
  & $python @arguments | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "pip-licenses failed with exit code $LASTEXITCODE" }
  return readNoticeFile $output
}

function runtimeNotices {
  param([string]$repo, [string]$python)
  $basePrefix = (& $python -c "import sys; print(sys.base_prefix)" | Out-String).Trim()
  if ($LASTEXITCODE -ne 0) { throw "could not read sys.base_prefix" }
  $pythonLicense = readNoticeFile (Join-Path $basePrefix "LICENSE.txt")
  $native = readNoticeFile (Join-Path $repo "packaging\nativeNotices.txt")
  return "Python license text, LICENSE.txt of the Python installation used for the build:`n`n$pythonLicense`n`n`n$native"
}

function fontNotices {
  param([string]$repo)
  $folder = Join-Path $repo "plinkathon\static\fonts"
  $bungee = readNoticeFile (Join-Path $folder "OFL-Bungee.txt")
  $atkinson = readNoticeFile (Join-Path $folder "OFL-AtkinsonHyperlegible.txt")
  return "Bungee`n`n$bungee`n`n`nAtkinson Hyperlegible`n`n$atkinson"
}

function writeNotices {
  param([string]$repo, [hashtable]$info, [string]$python, [string]$stage)
  $intro = "Third-party notices for Plinkathon v$($info.version) for Windows`n`n" +
    "This zip holds software from other projects. Their licenses and notices are below, in three parts.`n"
  $part1 = "PART 1. PYTHON PACKAGES`n`n" +
    "Each entry gives the package name, version, license name, project URL, and the license and notice files the package ships.`n" +
    "A package that ships no license text is listed with its license name and URL only. Code written in Rust or C inside a`n" +
    "package (pydantic-core, watchfiles, httptools, PyYAML) is covered only by the files its package ships.`n`n" + (packageNotices $repo $python)
  $part2 = "PART 2. PYTHON RUNTIME AND NATIVE LIBRARIES`n`n" + (runtimeNotices $repo $python)
  $part3 = "PART 3. FONTS`n`n" + (fontNotices $repo)
  writeText (Join-Path $stage "THIRD_PARTY_NOTICES.txt") ($intro + "`n`n" + $part1 + "`n`n`n" + $part2 + "`n`n`n" + $part3 + "`n")
}

function writeZip {
  # Not Compress-Archive: in 5.1 it writes some entry names with a backslash. Names here always use a forward slash.
  param([string]$stage, [string]$zip)
  Add-Type -AssemblyName System.IO.Compression
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $prefixLength = (Split-Path -Parent $stage).Length + 1
  $stream = [System.IO.File]::Open($zip, [System.IO.FileMode]::Create)
  $archive = New-Object System.IO.Compression.ZipArchive($stream, [System.IO.Compression.ZipArchiveMode]::Create)
  try {
    foreach ($file in (Get-ChildItem -LiteralPath $stage -Recurse -File | Sort-Object FullName)) {
      $entryName = $file.FullName.Substring($prefixLength).Replace("\", "/")
      $null = [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $file.FullName, $entryName, [System.IO.Compression.CompressionLevel]::Optimal)
    }
  } finally {
    $archive.Dispose()
    $stream.Dispose()
  }
}

function makeZip {
  param([string]$repo, [hashtable]$info, [string]$stage)
  $dist = Join-Path $repo "dist"
  New-Item -ItemType Directory -Force -Path $dist | Out-Null
  $zip = Join-Path $dist "$($info.name).zip"
  if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
  writeZip $stage $zip
  $hash = (Get-FileHash -Algorithm SHA256 -Path $zip).Hash.ToLower()
  writeText (Join-Path $dist "SHA256SUMS.txt") "$hash  $($info.name).zip`n"
  return $zip
}

function runBuild {
  $repo = Split-Path -Parent $PSScriptRoot
  $info = readAppInfo $repo
  $python = prepareVenv $repo
  checkNoticeVersions $repo $python
  buildExe $repo $python
  $stage = makeStage $repo $info
  copyStaticFiles $repo $stage
  writeSource $repo $info $stage
  writeNotices $repo $info $python $stage
  $zip = makeZip $repo $info $stage
  Write-Host $zip
}

runBuild
