@echo off
rem SPDX-License-Identifier: AGPL-3.0-or-later
rem Plinkathon for Windows: double-click to run. First run sets up a private Python environment.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Setting up Plinkathon for the first time...
  py -3 -m venv .venv 2>nul || python -m venv .venv
  if errorlevel 1 (
    echo Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick "Add to PATH".
    pause
    exit /b 1
  )
)
call .venv\Scripts\activate.bat
python -m pip install --disable-pip-version-check -q -r requirements.txt
python -m plinkathon
pause
