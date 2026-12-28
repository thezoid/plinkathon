@echo off
rem SPDX-License-Identifier: AGPL-3.0-or-later
rem Plinkathon for Windows: double-click to run. First run sets up a private Python environment.
setlocal
cd /d "%~dp0" || goto noFolder
rem Left over from another program, PYTHONHOME gives this Python the wrong standard library.
set "PYTHONHOME="
set "venvPython=.venv\Scripts\python.exe"
%venvPython% packaging\checkPython.py env >nul 2>nul && goto start
rem The open file is a lock: no second window can open it, and Windows closes it together with this one.
set "problem=locked"
call :setUp 9>.venv.lock || goto %problem%
del .venv.lock 2>nul

:start
%venvPython% -m pip install --disable-pip-version-check -q -r requirements.txt
%venvPython% -m plinkathon
pause
exit /b

:setUp
rem Another window may have finished this a moment ago.
%venvPython% packaging\checkPython.py env >nul 2>nul && exit /b 0
set "problem=noPython"
set "python=py -3"
%python% packaging\checkPython.py >nul 2>nul || set "python=python"
%python% packaging\checkPython.py >nul 2>nul || exit /b 1
set "problem=noEnvironment"
rem This removes .venv only when it is a link, and never what the link points to.
rmdir .venv 2>nul
echo Setting up Plinkathon for the first time...
%python% -m venv --clear .venv
%venvPython% packaging\checkPython.py env >nul 2>nul || exit /b 1
exit /b 0

:noFolder
echo Plinkathon can't run from a network folder. Copy its folder to this PC and start it there.
goto failed
:locked
echo Another window is setting up Plinkathon already, or this folder can't be written to. The line above says which.
goto failed
:noPython
echo Python 3.10 or newer is required. Get it from https://www.python.org/downloads/ and tick "Add to PATH".
goto failed
:noEnvironment
echo The .venv folder in the Plinkathon folder could not be made. The lines above say why.
:failed
pause
exit /b 1
