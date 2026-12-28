@echo off
rem SPDX-License-Identifier: AGPL-3.0-or-later
rem Plinkathon for Windows: double-click to run. First run sets up a private Python environment.
cd /d "%~dp0"
rem pip is the last thing a new environment gets, so without it the setup was cut off. This also fails when the Python it was made with is gone.
.venv\Scripts\python.exe -c "import importlib.metadata as m; raise SystemExit(not any(d.files for d in m.distributions(name='pip')))" >nul 2>nul
if errorlevel 1 (
  echo Setting up Plinkathon for the first time...
  py -3 -m venv --clear .venv 2>nul || python -m venv --clear .venv
  if errorlevel 1 (
    echo Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick "Add to PATH".
    pause
    exit /b 1
  )
)
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt
.venv\Scripts\python.exe -m plinkathon
pause
