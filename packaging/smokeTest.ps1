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

$lockMarker = "# build tools, not in the zip"
$startLimitS = 90  # a ceiling, not a target: see startLimitS in tests/conftest.py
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
    # PowerShell 7 hands on $null as an empty text, and .NET 9 and later then keep the variable instead of removing it
    $value = if ($null -eq $values[$name]) { [NullString]::Value } else { $values[$name] }
    [System.Environment]::SetEnvironmentVariable($name, $value, "Process")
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

function postJson {
  # Returns @{ status; body } and never throws: an HTTP error gives its status and a null body
  param([string]$url, $body)
  $json = ConvertTo-Json -InputObject $body -Compress -Depth 5
  try {
    $response = Invoke-WebRequest -Uri $url -Method Post -ContentType "application/json" -Body $json -UseBasicParsing -TimeoutSec 10
    return @{ status = [int]$response.StatusCode; body = ($response.Content | ConvertFrom-Json) }
  } catch {
    $failure = $_.Exception.Response
    if ($null -eq $failure) { return @{ status = 0; body = $null } }
    return @{ status = [int]$failure.StatusCode; body = $null }
  }
}

function waitForHealth {
  param([int]$port, $process)
  $deadline = (Get-Date).AddSeconds($startLimitS)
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

function readSourceUrl {
  param([string]$repo)
  $text = [System.IO.File]::ReadAllText((Join-Path $repo "plinkathon\__init__.py"))
  return [regex]::Match($text, 'sourceUrl\s*=\s*"([^"]+)"').Groups[1].Value.TrimEnd("/")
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

function hasText {
  param([string]$text, [string]$term)
  return $text.IndexOf($term, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
}

function normalizeName {
  param([string]$text)
  return ($text.ToLower() -replace "[-_.]", "-")
}

function loadZipNames {
  param([string]$zip)
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $archive = [System.IO.Compression.ZipFile]::OpenRead($zip)
  try { return @($archive.Entries | ForEach-Object { $_.FullName }) } finally { $archive.Dispose() }
}

function checkZipEntries {
  param([string[]]$names)
  $slashes = @($names | Where-Object { $_.Contains("\") })
  check "no backslash in zip entry names" ($slashes.Count -eq 0) "for example $($slashes | Select-Object -First 1)"
  $badFolders = @(".venv", ".git", "data")
  $badFiles = @("settings.json", "queue.json", "results.jsonl", "tokens.json", ".env")
  $found = @()
  foreach ($name in $names) {
    $parts = $name.TrimEnd("/").Split("/")
    $isBadFolder = @($parts | Where-Object { $badFolders -contains $_ }).Count -gt 0
    if ($isBadFolder -or ($badFiles -contains $parts[$parts.Count - 1])) { $found += $name }
  }
  check "no data, settings, Twitch tokens, .env, .venv or .git in the zip" ($found.Count -eq 0) "for example $($found | Select-Object -First 1)"
}

function checkTopFiles {
  param([string]$exeFolder, [string]$repo)
  foreach ($file in @("LICENSE", "SOURCE.txt", "THIRD_PARTY_NOTICES.txt", "START-HERE.txt")) {
    check "$file is in the top folder" (Test-Path -LiteralPath (Join-Path $exeFolder $file)) "missing"
  }
  $licensePath = Join-Path $exeFolder "LICENSE"
  if (-not (Test-Path -LiteralPath $licensePath)) { return }
  $isSame = (Get-FileHash -Path $licensePath).Hash -eq (Get-FileHash -Path (Join-Path $repo "LICENSE")).Hash
  check "LICENSE equals the repo file" $isSame "the files differ"
}

function checkSource {
  param([string]$exeFolder, [string]$repo, [string]$version)
  $path = Join-Path $exeFolder "SOURCE.txt"
  if (-not (Test-Path -LiteralPath $path)) { return }
  $text = [System.IO.File]::ReadAllText($path)
  $commit = gitText $repo @("rev-parse", "HEAD")
  $isModified = (gitText $repo @("status", "--porcelain")) -ne ""
  check "SOURCE.txt holds the tag URL" $text.Contains("$(readSourceUrl $repo)/tree/v$version") "tag URL missing"
  check "SOURCE.txt holds the commit" $text.Contains($commit) "commit missing"
  check "SOURCE.txt says modified exactly when the tree is" ($text.Contains("Working tree: modified") -eq $isModified) "tree is modified: $isModified"
}

function checkNotices {
  param([string]$exeFolder, [string]$repo)
  $path = Join-Path $exeFolder "THIRD_PARTY_NOTICES.txt"
  if (-not (Test-Path -LiteralPath $path)) { return }
  $text = [System.IO.File]::ReadAllText($path)
  $flat = normalizeName $text
  $packages = @(readShippedPackages (Join-Path $repo "packaging\requirements.lock"))
  $missing = @($packages | Where-Object { -not $flat.Contains((normalizeName $_)) })
  check "notices name all $($packages.Count) packages of the lock file" ($missing.Count -eq 0) "missing: $($missing -join ', ')"
  $terms = @("PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2", "OpenSSL", "libffi", "bzip2", "zlib", "liblzma", "libmpdec", "expat", "Bungee", "Atkinson Hyperlegible")
  $absent = @($terms | Where-Object { -not (hasText $text $_) })
  check "notices name the runtime, native libraries and fonts" ($absent.Count -eq 0) "missing: $($absent -join ', ')"
}

function checkDlls {
  param([string]$exeFolder)
  $known = @("python3*", "libcrypto*", "libssl*", "libffi*", "vcruntime*", "ucrtbase*", "api-ms-win-*")
  $unknown = @()
  foreach ($dll in @(Get-ChildItem -LiteralPath (Join-Path $exeFolder "_internal") -Recurse -File -Filter "*.dll")) {
    $isKnown = @($known | Where-Object { $dll.Name -like $_ }).Count -gt 0
    if (-not $isKnown) { $unknown += $dll.Name }
  }
  check "every dll in _internal is a library the notices name" ($unknown.Count -eq 0) "add to nativeNotices.txt: $($unknown -join ', ')"
}

function checkZipContents {
  param([string]$zip, [string]$exeFolder, [string]$repo, [string]$version)
  checkZipEntries (loadZipNames $zip)
  checkTopFiles $exeFolder $repo
  checkSource $exeFolder $repo $version
  checkNotices $exeFolder $repo
  checkDlls $exeFolder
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

function runVariables {
  param([int]$port, [string]$dataFolder, [string]$localFolder)
  $values = @{ PLINKATHON_PORT = "$port"; PLINKATHON_DATA = $null; LOCALAPPDATA = $localFolder }
  if ($dataFolder) { $values["PLINKATHON_DATA"] = $dataFolder }
  return $values
}

function startAndWait {
  param([string]$exeFolder, [hashtable]$variables, [string]$label)
  $process = startExe (Join-Path $exeFolder "plinkathon.exe") (Join-Path $script:scratch "start") $variables $label
  if (waitForHealth ([int]$variables["PLINKATHON_PORT"]) $process) { return $process }
  stopExe $process
  check "exe $label start answers /api/health" $false "no answer within $startLimitS seconds"
  return $null
}

function fingerprint {
  param([string]$folder)
  if (-not (Test-Path -LiteralPath $folder)) { return "absent" }
  $prefixLength = (Resolve-Path -LiteralPath $folder).Path.Length
  $entries = foreach ($file in (Get-ChildItem -LiteralPath $folder -Recurse -File | Sort-Object FullName)) {
    $hash = try { (Get-FileHash -Path $file.FullName).Hash } catch { "unreadable" }
    "$($file.FullName.Substring($prefixLength)) $hash"
  }
  return "present " + ($entries -join ";")
}

function readLogs {
  param([string]$label)
  $logs = Join-Path $script:scratch "logs"
  $text = ""
  foreach ($suffix in @("out", "err")) {
    $file = Join-Path $logs "$label.$suffix.txt"
    if (Test-Path -LiteralPath $file) { $text += [System.IO.File]::ReadAllText($file) }
  }
  return $text
}

function checkPages {
  param([string]$base, [string]$version, [string]$exeFolder, [string]$dataFolder)
  $health = (getText "$base/api/health") | ConvertFrom-Json
  check "health says ok and version $version" ($health.ok -eq $true -and $health.version -eq $version) "got ok=$($health.ok) version=$($health.version)"
  check "/overlay holds the board" ((getText "$base/overlay") -match 'id="board"') "id=board missing"
  check "/static/overlay.js holds the tuning constants" ((getText "$base/static/overlay.js") -match "const tuning") "const tuning missing"
  check "/themes/neon.css is served" ((getStatus "$base/themes/neon.css") -eq 200) "not 200"
  check "settings.json is in the scratch data folder" (Test-Path -LiteralPath (Join-Path $dataFolder "settings.json")) "missing"
  $startFolder = Join-Path $script:scratch "start"
  $isQuiet = (@(Get-ChildItem -Force -LiteralPath $startFolder).Count -eq 0) -and -not (Test-Path -LiteralPath (Join-Path $exeFolder "data"))
  check "start folder empty and no data folder next to the exe" $isQuiet "something was written"
}

function writeTestWav {
  # A 16-bit mono 8000 Hz WAV of silence: RIFF header, fmt chunk, data chunk
  param([string]$path, [double]$seconds)
  $dataLength = [int]($seconds * 8000) * 2
  $ascii = [System.Text.Encoding]::ASCII
  $writer = New-Object System.IO.BinaryWriter([System.IO.File]::Create($path))
  try {
    $writer.Write($ascii.GetBytes("RIFF"))
    $writer.Write([int](36 + $dataLength))
    $writer.Write($ascii.GetBytes("WAVE"))
    $writer.Write($ascii.GetBytes("fmt "))
    $writer.Write([int]16)
    $writer.Write([uint16]1)
    $writer.Write([uint16]1)
    $writer.Write([int]8000)
    $writer.Write([int]16000)
    $writer.Write([uint16]2)
    $writer.Write([uint16]16)
    $writer.Write($ascii.GetBytes("data"))
    $writer.Write([int]$dataLength)
    $writer.Write((New-Object byte[] $dataLength))
  } finally {
    $writer.Close()
  }
}

function getContentType {
  # 5.1 returns one string for a header and 7 returns a string array, so join it
  param([string]$url)
  $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10
  return (@($response.Headers["Content-Type"]) -join ", ")
}

function checkSoundFiles {
  param([string]$base, [string]$dataFolder)
  $folder = Join-Path $dataFolder "sounds"
  check "the sounds folder is in the scratch data folder" (Test-Path -LiteralPath $folder -PathType Container) "missing"
  if (-not (Test-Path -LiteralPath $folder -PathType Container)) { return }
  writeTestWav (Join-Path $folder "tick.wav") 0.2
  $type = getContentType "$base/sounds/tick.wav"
  check "a WAV in the data folder's sounds folder is served as audio/wav" ($type.StartsWith("audio/wav")) "content type: $type"
  check "a sound name that is not in the folder answers 404" ((getStatus "$base/sounds/missing.wav") -eq 404) "not 404"
  $listing = (getText "$base/api/sounds") | ConvertFrom-Json
  $tick = @($listing.files | Where-Object { $_.name -eq "tick.wav" })
  check "the sounds list shows the WAV as usable" ($tick.Count -eq 1 -and $tick[0].status -eq "ok") "got $($tick.Count) entries, status $($tick | ForEach-Object { $_.status })"
  foreach ($file in @("sound.js", "landing.js", "soundfield.js", "slotdetail.js")) {
    check "/static/$file is served" ((getStatus "$base/static/$file") -eq 200) "not 200"
  }
}

function checkMomentFiles {
  param([string]$base)
  foreach ($file in @("moments.js", "keyframefield.js", "timeline.js")) {
    check "/static/$file is served" ((getStatus "$base/static/$file") -eq 200) "not 200"
  }
  $badText = '[{"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1}]'
  $refused = postJson "$base/api/keyframes/check" @{ kind = "enter"; text = $badText }
  $isRefused = $refused.status -eq 200 -and $null -ne $refused.body -and $refused.body.ok -eq $false
  check "the keyframe check refuses a separate scale key" $isRefused "status $($refused.status)"
  $expected = "Entrance keyframes, frame 1: scale is not supported in OBS 30."
  $message = if ($null -ne $refused.body) { [string]$refused.body.message } else { "" }
  check "the keyframe check names the frame and the key" ($message.StartsWith($expected)) "message: $message"
  $goodText = '[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]'
  $accepted = postJson "$base/api/keyframes/check" @{ kind = "enter"; text = $goodText }
  $isAccepted = $accepted.status -eq 200 -and $null -ne $accepted.body -and $accepted.body.ok -eq $true
  check "the keyframe check accepts the example entrance" $isAccepted "status $($accepted.status)"
}

function checkPresetFiles {
  param([string]$base)
  foreach ($file in @("presets.js", "resend.js")) {
    check "/static/$file is served" ((getStatus "$base/static/$file") -eq 200) "not 200"
  }
  $schema = (getText "$base/api/settings/schema") | ConvertFrom-Json
  $presets = @($schema.'$defs'.OutputSettings.properties.targets.presets)
  $keys = @($presets | ForEach-Object { $_.key })
  $hasTimers = ($keys -contains "subathonManager") -and ($keys -contains "mixItUp") -and ($keys -contains "stagetimer")
  check "the exe offers the Subathon Manager, Mix It Up and Stagetimer presets" $hasTimers "preset keys: $($keys -join ', ')"
  $subathon = @($presets | Where-Object { $_.key -eq "subathonManager" })
  if ($subathon.Count -ne 1) { check "the exe offers the Subathon Manager preset with its check record" $false "found $($subathon.Count)"; return }
  $body = [string]$subathon[0].target.bodyTemplate
  check "the Subathon Manager preset sends a result id of its own" ($body.Contains("{dropGuid}")) "body: $body"
  $record = $subathon[0].check
  $isChecked = $null -ne $record -and $record.version -eq "v2.0.5" -and $record.how -eq "documentation and source"
  check "the Subathon Manager preset carries its check record (v2.0.5, documentation and source)" $isChecked "check: $($record | ConvertTo-Json -Compress)"
}

function checkTwitchFiles {
  param([string]$base)
  foreach ($file in @("twitchcard.js", "twitchcopy.js", "twitchcard.css")) {
    check "/static/$file is served" ((getStatus "$base/static/$file") -eq 200) "not 200"
  }
  $schema = (getText "$base/api/settings/schema") | ConvertFrom-Json
  $fields = @($schema.'$defs'.TwitchSettings.properties.PSObject.Properties | ForEach-Object { $_.Name })
  check "the exe's schema offers TwitchSettings with clientId as the first field" ($fields.Count -gt 0 -and $fields[0] -eq "clientId") "fields: $($fields -join ', ')"
  $status = (getText "$base/api/sources/twitch/status") | ConvertFrom-Json
  $isOff = $status.status -eq "off" -and $status.configured -eq $false
  check "the Twitch status is off and not configured on a first start" $isOff "status $($status.status), configured $($status.configured)"
}

function checkTokenRule {
  param([string]$base)
  $plain = getStatus "$base/api/settings"
  $behindProxy = getStatus "$base/api/settings" @{ "X-Forwarded-For" = "127.0.0.1" }
  check "token asked behind a proxy header (200 plain, 401 with X-Forwarded-For)" ($plain -eq 200 -and $behindProxy -eq 401) "plain $plain, with header $behindProxy"
}

function checkSecondCopy {
  param([string]$exeFolder, [hashtable]$variables, [string]$dataFolder)
  $port = [int]$variables["PLINKATHON_PORT"]
  $before = fingerprint $dataFolder
  $second = startExe (Join-Path $exeFolder "plinkathon.exe") (Join-Path $script:scratch "start") $variables "second"
  $hasExited = $second.WaitForExit($startLimitS * 1000)
  if (-not $hasExited) { stopExe $second }
  $exitCode = if ($hasExited) { $second.ExitCode } else { "still running" }
  check "second copy exits with code 1 within $startLimitS seconds" ($hasExited -and $exitCode -eq 1) "exit code: $exitCode"
  check "second copy output says the port is in use" ((readLogs "second").Contains("Port $port is already in use")) "no 'Port $port is already in use' in its output"
  check "second copy leaves the data folder as it was" ((fingerprint $dataFolder) -eq $before) "files in the data folder changed"
  check "second copy leaves the first copy running" ((getStatus "http://127.0.0.1:$port/api/health") -eq 200) "first copy does not answer"
}

function checkFirstStart {
  param([string]$exeFolder, [string]$version)
  $port = getFreePort
  $dataFolder = Join-Path $script:scratch "data1"
  $variables = runVariables $port $dataFolder (Join-Path $script:scratch "local")
  $process = startAndWait $exeFolder $variables "first"
  if ($null -eq $process) { return }
  try {
    check "exe starts and answers /api/health without Python on PATH" $true
    $addresses = @(Get-NetTCPConnection -OwningProcess $process.Id -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $_.LocalAddress } | Sort-Object -Unique)
    check "the exe listens on 127.0.0.1 only" (($addresses -join ", ") -eq "127.0.0.1") "it listens on: $($addresses -join ', ')"
    checkPages "http://127.0.0.1:$port" $version $exeFolder $dataFolder
    checkSoundFiles "http://127.0.0.1:$port" $dataFolder
    checkMomentFiles "http://127.0.0.1:$port"
    checkPresetFiles "http://127.0.0.1:$port"
    checkTwitchFiles "http://127.0.0.1:$port"
    checkTokenRule "http://127.0.0.1:$port"
    checkSecondCopy $exeFolder $variables $dataFolder
  } finally {
    stopExe $process
  }
}

function checkLocalAppDataDefault {
  param([string]$exeFolder, [string]$localFolder)
  $process = startAndWait $exeFolder (runVariables (getFreePort) "" $localFolder) "default"
  if ($null -eq $process) { return }
  stopExe $process
  $settings = Join-Path $localFolder "Plinkathon\settings.json"
  check "LOCALAPPDATA default: settings.json is in Plinkathon under it" (Test-Path -LiteralPath $settings) "missing"
  $isQuiet = -not (Test-Path -LiteralPath (Join-Path $exeFolder "data")) -and -not (Test-Path -LiteralPath (Join-Path $script:scratch "start\data"))
  check "LOCALAPPDATA default: no data folder next to the exe or in the start folder" $isQuiet "a data folder appeared"
}

function checkDataBesideExe {
  param([string]$exeFolder, [string]$localFolder)
  $settings = Join-Path $localFolder "Plinkathon\settings.json"
  $stamp = (Get-Item -LiteralPath $settings).LastWriteTimeUtc.Ticks
  $beside = Join-Path $exeFolder "data"
  New-Item -ItemType Directory -Path $beside | Out-Null
  $process = startAndWait $exeFolder (runVariables (getFreePort) "" $localFolder) "beside"
  if ($null -eq $process) { return }
  stopExe $process
  check "data next to the exe: settings.json is in that folder" (Test-Path -LiteralPath (Join-Path $beside "settings.json")) "missing"
  check "data next to the exe: the LOCALAPPDATA file was not touched" ((Get-Item -LiteralPath $settings).LastWriteTimeUtc.Ticks -eq $stamp) "time stamp changed"
}

function checkEnvironmentOverride {
  param([string]$exeFolder, [string]$localFolder)
  $beside = Join-Path $exeFolder "data"
  $before = fingerprint $beside
  $override = Join-Path $script:scratch "data3"
  $process = startAndWait $exeFolder (runVariables (getFreePort) $override $localFolder) "override"
  if ($null -eq $process) { return }
  stopExe $process
  check "PLINKATHON_DATA override: settings.json is in the named folder" (Test-Path -LiteralPath (Join-Path $override "settings.json")) "missing"
  check "PLINKATHON_DATA override: the data folder next to the exe was not touched" ((fingerprint $beside) -eq $before) "files changed"
}

function waitUntil {
  param([scriptblock]$condition, [int]$seconds = 10)
  $deadline = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $deadline) {
    if (& $condition) { return $true }
    Start-Sleep -Milliseconds 250
  }
  return [bool](& $condition)
}

function postText {
  # The export answer as text, for a search. A refusal gives an empty string.
  param([string]$url, [string]$json)
  try {
    return (Invoke-WebRequest -Uri $url -Method Post -ContentType "application/json" -Body $json -UseBasicParsing -TimeoutSec 10).Content
  } catch { return "" }
}

function writeSeedTokens {
  # A token file issued for another Client ID, written without a byte order mark (the app's JSON reader needs that)
  param([string]$path, [string]$sentinel)
  $json = '{"version":1,"clientId":"fake-other-app","userId":"1","login":"smoke","accessToken":"' + $sentinel + '","refreshToken":"' + $sentinel + '","scopes":["channel:read:subscriptions"],"obtainedAt":1000000,"expiresAt":15400000}'
  [System.IO.File]::WriteAllText($path, $json)
}

function checkSeedAnswers {
  param([string]$base, [string]$folder, [string]$sentinel)
  $isOff = waitUntil { (((getText "$base/api/sources/twitch/status") | ConvertFrom-Json).status -eq "off") -and -not (Test-Path -LiteralPath (Join-Path $folder "tokens.json")) }
  check "the exe reads tokens.json from its data folder and discards one for another Client ID" $isOff "the file is still there or the status is not off"
  $settings = getText "$base/api/settings"
  $answers = @{
    "/api/settings" = $settings
    "/api/health" = (getText "$base/api/health")
    "/api/results" = (getText "$base/api/results")
    "/api/sources/twitch/status" = (getText "$base/api/sources/twitch/status")
    "/api/settings/export" = (postText "$base/api/settings/export" $settings)
  }
  $leaks = @($answers.Keys | Where-Object { $answers[$_].Contains($sentinel) })
  check "the seeded token appears in no API answer" ($leaks.Count -eq 0) "found in: $($leaks -join ', ')"
}

function checkTwitchSeed {
  param([string]$exeFolder, [string]$localFolder)
  $sentinel = "fake-smoke-sentinel"
  $folder = Join-Path $script:scratch "data4"
  New-Item -ItemType Directory -Path $folder | Out-Null
  writeSeedTokens (Join-Path $folder "tokens.json") $sentinel
  $port = getFreePort
  $process = startAndWait $exeFolder (runVariables $port $folder $localFolder) "twitchseed"
  if ($null -eq $process) { return }
  try {
    checkSeedAnswers "http://127.0.0.1:$port" $folder $sentinel
  } finally {
    stopExe $process
  }
  check "the seeded token appears in no log line" (-not (readLogs "twitchseed").Contains($sentinel)) "found in the output"
}

function checkDataFolderOrder {
  param([string]$exeFolder)
  $localFolder = Join-Path $script:scratch "local2"
  checkLocalAppDataDefault $exeFolder $localFolder
  checkDataBesideExe $exeFolder $localFolder
  checkEnvironmentOverride $exeFolder $localFolder
  checkTwitchSeed $exeFolder $localFolder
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

function realFolderState {
  # The folder a streamer would really use. Compared before and after, and its path is never printed.
  $localAppData = [System.Environment]::GetEnvironmentVariable("LOCALAPPDATA", "Process")
  if (-not $localAppData) { return "absent" }
  return fingerprint (Join-Path $localAppData "Plinkathon")
}

function checkAfterwards {
  param([string]$realBefore)
  $left = @($script:startedIds | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq "plinkathon" } })
  check "no plinkathon process started by this test is still running" ($left.Count -eq 0) "still running: $($left -join ', ')"
  check "scratch folders are removed" (-not (Test-Path -LiteralPath $script:scratch)) "scratch folder is still there"
  check "the real Plinkathon folder under LOCALAPPDATA is unchanged ($($realBefore.Split(' ')[0]) before and after)" ((realFolderState) -eq $realBefore) "it changed"
}

function runSmoke {
  $repo = Split-Path -Parent $PSScriptRoot
  $version = readVersion $repo
  if ($Build) { buildZip $repo }
  if (-not $Zip) { $Zip = Join-Path $repo "dist\plinkathon-v$version-windows.zip" }
  if (-not (Test-Path -LiteralPath $Zip)) { throw "No zip at $Zip. Run with -Build." }
  $zipPath = (Resolve-Path -LiteralPath $Zip).Path
  $realBefore = realFolderState
  $script:scratch = Join-Path ([System.IO.Path]::GetTempPath()) ("plinkathon-smoke-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
  New-Item -ItemType Directory -Force -Path (Join-Path $script:scratch "logs"), (Join-Path $script:scratch "start") | Out-Null
  [System.IO.File]::WriteAllText((Join-Path $script:scratch "logs\empty.txt"), "")
  try {
    $exeFolder = extractZip $zipPath
    checkZipContents $zipPath $exeFolder $repo $version
    checkFirstStart $exeFolder $version
    checkDataFolderOrder $exeFolder
  } finally {
    if ($script:failed) { showOutputs }
    cleanUp
  }
  checkAfterwards $realBefore
  if ($script:failed) { exit 1 }
  Write-Host "smoke ok: $(Split-Path $zipPath -Leaf), commit $(gitText $repo @('rev-parse', '--short', 'HEAD'))"
}

runSmoke
