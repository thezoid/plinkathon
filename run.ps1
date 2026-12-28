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

# pip is the last thing a new environment gets, so without it the setup was cut off. This is also false when the Python it was made with is gone.
function testEnvironment {
  if (-not (Test-Path ".venv\Scripts\python.exe")) { return $false }
  & .\.venv\Scripts\python.exe -c "import importlib.metadata as m; raise SystemExit(not any(d.files for d in m.distributions(name='pip')))"
  return $LASTEXITCODE -eq 0
}

if (-not (testEnvironment)) {
  Write-Host "Setting up Plinkathon for the first time..."
  # Works in Windows PowerShell 5.1 and PowerShell 7
  $launcher = Get-Command py -ErrorAction SilentlyContinue
  $python = Get-Command python -ErrorAction SilentlyContinue
  if ($launcher) { & $launcher.Source -3 -m venv --clear .venv }
  if ($python -and -not (testEnvironment)) { & $python.Source -m venv --clear .venv }  # no py launcher, or one that finds no Python
  if (-not (testEnvironment)) {
    Write-Error "Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick 'Add to PATH'."
  }
}

& .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt
$env:PLINKATHON_PORT = "$Port"
$env:PLINKATHON_OPEN_BROWSER = if ($NoBrowser) { "0" } else { "1" }
& .\.venv\Scripts\python.exe -m plinkathon
