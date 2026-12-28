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
Set-Location -Path $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
  Write-Host "Setting up Plinkathon for the first time..."
  # Works in Windows PowerShell 5.1 and PowerShell 7
  $launcher = Get-Command py -ErrorAction SilentlyContinue
  $python = Get-Command python -ErrorAction SilentlyContinue
  if ($launcher) { & $launcher.Source -3 -m venv .venv }
  elseif ($python) { & $python.Source -m venv .venv }
  if (-not (Test-Path ".venv\Scripts\python.exe")) {  # no Python, or a py launcher that finds none
    Write-Error "Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick 'Add to PATH'."
  }
}

& .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt
$env:PLINKATHON_PORT = "$Port"
$env:PLINKATHON_OPEN_BROWSER = if ($NoBrowser) { "0" } else { "1" }
& .\.venv\Scripts\python.exe -m plinkathon
