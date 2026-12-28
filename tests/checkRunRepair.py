# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks that run.bat and run.ps1 start from an environment that is missing, whole or broken, on Windows.

Run it by hand with any Python: python tests/checkRunRepair.py
A stub stands in for the app and the requirements are empty, so it needs no network. packaging/checkRunScripts.ps1
starts the real app from a fresh clone. Works in build/runRepair, which it removes. Takes a minute or two.
"""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

repoRoot = Path(__file__).resolve().parent.parent
workDir = repoRoot / "build" / "runRepair"
wholeEnv, envWithoutPip = workDir / "whole env", workDir / "env without pip"
shells = {
    "run.bat": ["cmd", "/c"],
    "run.ps1 in Windows PowerShell": ["powershell", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File"],
    "run.ps1 in PowerShell 7": ["pwsh", "-NoProfile", "-File"],
}


def makeNothing(folder):
    pass


def makeWhole(folder):
    shutil.copytree(wholeEnv, folder / ".venv")


def makeWithoutPip(folder):
    shutil.copytree(envWithoutPip, folder / ".venv")


def makeCutInPip(folder):
    """The window was closed while pip was being copied: its list of files comes last."""
    makeWhole(folder)
    next((folder / ".venv/Lib/site-packages").glob("pip-*.dist-info/RECORD")).unlink()


def makeWithoutActivate(folder):
    """The window was closed after pip was in: the activate scripts come last of all."""
    makeWhole(folder)
    (folder / ".venv/Scripts/activate.bat").unlink()


def makePythonGone(folder):
    makeWhole(folder)
    config = folder / ".venv/pyvenv.cfg"
    gone = {"home": r"C:\gone\Python312", "executable": r"C:\gone\Python312\python.exe"}
    lines = [line.partition(" = ") for line in config.read_text().splitlines()]
    config.write_text("\n".join(f"{name} = {gone.get(name, value)}" for name, _, value in lines))


# name -> how .venv starts out, whether it has to be made again, and the environment variables
cases = {
    "fresh": (makeNothing, True, {}),
    "whole": (makeWhole, False, {}),
    "without activate": (makeWithoutActivate, False, {}),
    "without pip": (makeWithoutPip, True, {}),
    "cut off in pip": (makeCutInPip, True, {}),
    "python gone": (makePythonGone, True, {}),
    "folder [new]": (makeNothing, True, {}),
    "py finds no python": (makeNothing, True, {"PY_PYTHON": "3.99", "PY_PYTHON3": "3.99"}),
}


def makeFolder(folder, make):
    (folder / "plinkathon").mkdir(parents=True)
    (folder / "elsewhere").mkdir()
    for name in ("run.bat", "run.ps1"):
        shutil.copy(repoRoot / name, folder)
    (folder / "requirements.txt").write_text("")
    (folder / "plinkathon/__init__.py").write_text("")
    (folder / "plinkathon/__main__.py").write_text("import os, sys\nprint('ran', sys.prefix, 'in', os.getcwd())\n")
    make(folder)
    if (folder / ".venv").exists():
        (folder / ".venv/marker").write_text("gone once the environment is made again")


def checkOne(job):
    case, shell = job
    make, isMadeAgain, variables = cases[case]
    folder = workDir / shell / case
    makeFolder(folder, make)
    leftOut = ("VIRTUAL_ENV", "PYTHONHOME", "PYTHONPATH", "PSModulePath")
    env = {k: v for k, v in os.environ.items() if k not in leftOut} | variables
    command = [*shells[shell], str(folder / shell.split()[0])]
    done = subprocess.run(command, cwd=folder / "elsewhere", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=300)
    output = done.stdout + done.stderr
    hasRun = f"ran {folder / '.venv'} in {folder}".lower() in output.lower()
    isKept = (folder / ".venv/marker").exists()
    return hasRun and isKept is not isMadeAgain, f"{shell}, {case}", output


def main():
    if sys.platform != "win32":
        raise SystemExit("run.bat and run.ps1 only run on Windows")
    shutil.rmtree(workDir, ignore_errors=True)
    subprocess.run(["py", "-3", "-m", "venv", str(wholeEnv)], check=True)
    subprocess.run(["py", "-3", "-m", "venv", "--without-pip", str(envWithoutPip)], check=True)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(checkOne, [(case, shell) for case in cases for shell in shells]))
    for isOk, name, output in results:
        print(f"ok   {name}" if isOk else f"FAIL {name}\n{output[-900:]}")
    shutil.rmtree(workDir, ignore_errors=True)
    failed = sum(not isOk for isOk, _, _ in results)
    print("all checks passed" if not failed else f"{failed} failed")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
