# SPDX-License-Identifier: AGPL-3.0-or-later
# Plinkathon for Windows PowerShell. First run sets up a private Python environment in .venv.
#   .\run.ps1                 start Plinkathon
#   .\run.ps1 -Port 8800      use another port
#   .\run.ps1 -NoBrowser      don't open the dashboard
param(
  [int]$Port = 8777,
  [switch]$NoBrowser
)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue  # left over from another program, it gives this Python the wrong standard library
$venv = Join-Path $PSScriptRoot ".venv"
$venvPython = ".\.venv\Scripts\python.exe"
$check = "packaging\checkPython.py"
if (-not (Test-Path -LiteralPath "$PSScriptRoot\$check")) {
  Write-Error "Files of Plinkathon are missing next to run.ps1. Extract the whole ZIP first, then start run.ps1 in the new folder."
}

# Runs a program and says whether it worked. One that is not there, or is damaged, did not.
function testRun {
  param([string]$program, [string[]]$arguments)
  $ErrorActionPreference = "SilentlyContinue"
  try { & $program @arguments 2>&1 | Out-Null } catch { return $false }
  return $LASTEXITCODE -eq 0
}

function makeEnvironment {
  $hasLauncher = testRun "py" "-3", $check
  if (-not $hasLauncher -and -not (testRun "python" $check)) {
    Write-Error "Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick 'Add to PATH'."
  }
  try { [System.IO.Directory]::Delete($venv) } catch { }  # removes .venv only when it is a link (or empty), and never what the link points to
  Write-Host "Setting up Plinkathon for the first time..."
  if ($hasLauncher) { & py -3 -m venv --clear .venv } else { & python -m venv --clear .venv }
  if (-not (testRun $venvPython $check, "env")) {
    Write-Error "The .venv folder in the Plinkathon folder could not be made. The lines above say why."
  }
}

# The open file is a lock: no second window can open it, and Windows closes it together with this one.
try { $lock = [System.IO.File]::Open("$venv.lock", "OpenOrCreate", "Write", "None") } catch {
  Write-Error "Another window is setting up Plinkathon already, or this folder can't be written to. $($_.Exception.InnerException.Message)"
}
try {
  if (-not (testRun $venvPython $check, "env")) { makeEnvironment }
  & $venvPython -m pip install --disable-pip-version-check -q -r requirements.txt  # without a network the packages that are there will do
} finally { $lock.Dispose() }
Remove-Item -LiteralPath "$venv.lock" -ErrorAction SilentlyContinue

$env:PLINKATHON_PORT = "$Port"
$env:PLINKATHON_OPEN_BROWSER = if ($NoBrowser) { "0" } else { "1" }
& $venvPython -m plinkathon
