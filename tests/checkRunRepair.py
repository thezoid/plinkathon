# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checks that run.bat and run.ps1 start from an environment that is missing, whole or broken, on Windows, and delete nothing else.

Run it by hand with any Python: python tests/checkRunRepair.py
A stub stands in for the app and the requirements are empty, so it needs no network. packaging/checkRunScripts.ps1
starts the real app from a fresh clone. Works in build/runRepair, which it removes. Takes about five minutes.
"""

import os
import shutil
import subprocess
import sys
import time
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


def makeWithUv(folder):
    """uv makes an environment without pip, and puts the packages in itself."""
    makeWithoutPip(folder)
    package = folder / ".venv/Lib/site-packages/fastapi"
    package.mkdir()
    (package / "__init__.py").write_text("")


def makeLink(folder):
    """.venv is a link to a folder with something else in it."""
    (folder / "linked").mkdir()
    (folder / "linked/notes.txt").write_text("not Plinkathon's")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(folder / ".venv"), str(folder / "linked")], check=True, capture_output=True)


def makeCutInPip(folder):
    """The window was closed while pip was being copied: its list of files comes last."""
    makeWhole(folder)
    next((folder / ".venv/Lib/site-packages").glob("pip-*.dist-info/RECORD")).unlink()


def makeDamaged(folder):
    """What a power cut can leave of a file."""
    makeWhole(folder)
    (folder / ".venv/Scripts/python.exe").write_bytes(bytes(250_000))


def makePythonGone(folder):
    makeWhole(folder)
    config = folder / ".venv/pyvenv.cfg"
    gone = {"home": r"C:\gone\Python312", "executable": r"C:\gone\Python312\python.exe"}
    lines = [line.partition(" = ") for line in config.read_text().splitlines()]
    config.write_text("\n".join(f"{name} = {gone.get(name, value)}" for name, _, value in lines))


def makeInTheWay(folder):
    (folder / ".venv").write_text("not a folder")


def makeNotExtracted(folder):
    """Explorer unpacks one file only when it is opened inside the ZIP."""
    shutil.rmtree(folder / "packaging")


noPython = {"PATH": str(Path(os.environ["SystemRoot"], "System32"))}
batchPython = {"PATH": str(workDir / "shim") + os.pathsep + noPython["PATH"]}
noLibrary = {"PYTHONHOME": str(workDir / "no library here")}

# name -> how .venv starts out, whether it has to be made again, and the environment variables
cases = {
    "fresh": (makeNothing, True, {}),
    "whole": (makeWhole, False, {}),
    "made with uv": (makeWithUv, False, {}),
    "link": (makeLink, True, {}),
    "fresh with PYTHONHOME": (makeNothing, True, noLibrary),
    "without pip": (makeWithoutPip, True, {}),
    "cut off in pip": (makeCutInPip, True, {}),
    "python gone": (makePythonGone, True, {}),
    "python is a batch file": (makeNothing, True, batchPython),
    "folder [new]": (makeNothing, True, {}),
    "damaged": (makeDamaged, True, {}),
    "py finds no python": (makeNothing, True, {"PY_PYTHON": "3.99", "PY_PYTHON3": "3.99"}),
}


def makeFolder(folder, make):
    (folder / "plinkathon").mkdir(parents=True)
    (folder / "elsewhere").mkdir()
    for name in ("run.bat", "run.ps1"):
        shutil.copy(repoRoot / name, folder)
    (folder / "packaging").mkdir()
    shutil.copy(repoRoot / "packaging/checkPython.py", folder / "packaging")
    (folder / "requirements.txt").write_text("")
    (folder / "plinkathon/__init__.py").write_text("")
    (folder / "plinkathon/__main__.py").write_text("import os, sys\nprint('ran', sys.prefix, 'in', os.getcwd())\n")
    make(folder)
    if (folder / ".venv").is_dir():
        (folder / ".venv/marker").write_text("gone once the environment is made again")


# name -> how the folder starts out, more variables, what the window has to say
refusals = {
    "no python": (makeNothing, noPython, "Python 3.10 or newer is required"),
    "a file called .venv": (makeInTheWay, {}, "could not be made"),
    "inside the ZIP": (makeNotExtracted, {}, "Extract the whole ZIP first"),
}


def startScript(shell, folder, variables=None, cwd=None):
    leftOut = ("VIRTUAL_ENV", "PYTHONHOME", "PYTHONPATH", "PSModulePath")
    env = {k: v for k, v in os.environ.items() if k not in leftOut} | (variables or {})
    command = [*shells[shell], str(folder) + "\\" + shell.split()[0]]
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "text": True, "errors": "replace"}
    return subprocess.Popen(command, cwd=cwd or folder / "elsewhere", env=env, **options)


def hasRun(folder, output):
    return f"ran {folder / '.venv'} in {folder}".lower() in output.lower()


def checkOne(case, shell):
    make, isMadeAgain, variables = cases[case]
    folder = workDir / shell / case
    makeFolder(folder, make)
    output = startScript(shell, folder, variables).communicate(timeout=300)[0]
    isKept = (folder / ".venv/marker").exists()
    areNotesKept = make is not makeLink or (folder / "linked/notes.txt").exists()
    return hasRun(folder, output) and isKept is not isMadeAgain and areNotesKept, f"{shell}, {case}", output


def checkRefusal(case, shell):
    make, variables, message = refusals[case]
    folder = workDir / shell / case
    makeFolder(folder, make)
    process = startScript(shell, folder, variables)
    output = process.communicate(timeout=300)[0]
    said = [text for _, _, text in refusals.values() if text in " ".join(output.split())]
    return said == [message] and "Another window" not in output and process.returncode == 1, f"{shell}, {case}: says why and stops", output


def checkSecondStart(gapS, shell):
    """A second double click while the first window still sets up: one of them starts, and the other says why it doesn't. A gap of 0.3 s has both look before either has begun."""
    folder = workDir / shell / f"twice {gapS}"
    makeFolder(folder, makeNothing)
    first = startScript(shell, folder)
    time.sleep(gapS)
    second = startScript(shell, folder)
    outputs = [process.communicate(timeout=300)[0] for process in (first, second)]
    areClear = [hasRun(folder, output) or "Another window is setting up" in " ".join(output.split()) for output in outputs]
    isOk = any(hasRun(folder, output) for output in outputs) and all(areClear)
    return isOk, f"{shell}, started again after {gapS} s", "\n--- second\n".join(output[-900:] for output in outputs)


def checkNetworkFolder(_, shell):
    """cmd can't enter \\\\server\\share, so it stays in the folder it was started from. That can be another project."""
    folder, other = workDir / shell / "network", workDir / shell / "other project"
    makeFolder(folder, makeNothing)
    makeFolder(other, makeWithoutPip)
    share = Path(f"\\\\localhost\\{folder.drive[0]}$") / folder.relative_to(folder.anchor)
    if not share.exists():
        return True, f"{shell}, network folder: not checked, this PC does not share its drives with itself", ""
    output = startScript(shell, share, cwd=other).communicate(timeout=300)[0]
    return (other / ".venv/marker").exists() and "network folder" in output, f"{shell}, network folder", output


def main():
    if sys.platform != "win32":
        raise SystemExit("run.bat and run.ps1 only run on Windows")
    shutil.rmtree(workDir, ignore_errors=True)
    subprocess.run(["py", "-3", "-m", "venv", str(wholeEnv)], check=True)
    subprocess.run(["py", "-3", "-m", "venv", "--without-pip", str(envWithoutPip)], check=True)
    basePython = subprocess.run(["py", "-3", "-c", "import sys; print(sys.executable)"], check=True, capture_output=True, text=True).stdout.strip()
    (workDir / "shim").mkdir()
    (workDir / "shim/python.bat").write_text(f'@"{basePython}" %*\n')  # like the one of pyenv
    jobs = [(checkOne, case, shell) for case in cases for shell in shells if (case, shell) != ("damaged", "run.bat")]  # cmd could open a message box
    jobs += [(checkRefusal, case, shell) for case in refusals for shell in shells]
    jobs.append((checkNetworkFolder, None, "run.bat"))
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda job: job[0](*job[1:]), jobs))
    with ThreadPoolExecutor(3) as pool:  # apart from the others, because a busy PC would change what a gap means
        results += pool.map(lambda job: checkSecondStart(*job), [(gapS, shell) for gapS in (0.3, 3) for shell in shells])
    for isOk, name, output in results:
        print(f"ok   {name}" if isOk else f"FAIL {name}\n{output[-900:]}")
    shutil.rmtree(workDir, ignore_errors=True)
    failed = sum(not isOk for isOk, _, _ in results)
    print("all checks passed" if not failed else f"{failed} failed")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
