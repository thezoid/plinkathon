# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared helpers for the check*.py browser scripts. Not a pytest file (the name keeps pytest from collecting it).

The scripts start their own server on a scratch data folder and a free port, drive it with the
local API and a Playwright browser, and always stop the server through the process handle they
started. Playwright is not a project dependency: it comes from the Python that runs the script.

The server runs under the Python named by PLINKATHON_PYTHON when that is set, and otherwise under the checkout's .venv.
In a checkout with no .venv (a git worktree, for example), set it to a Python that has the project's packages.
"""

import json
import math
import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.request
import wave
from pathlib import Path

repoRoot = Path(__file__).resolve().parent.parent
startLimitS = 90  # a ceiling, not a target: see startLimitS in conftest.py
failures = []


def report(name, passed, detail=""):
    print(f"{'ok  ' if passed else 'FAIL'} {name}" + ("" if passed else f": {detail}"))
    if not passed:
        failures.append(name)


def finish():
    """Print the summary line and exit 1 when any check failed."""
    print(f"{len(failures)} failed" if failures else "all checks passed")
    sys.exit(1 if failures else 0)


def venvPython():
    override = os.environ.get("PLINKATHON_PYTHON", "").strip()
    if override:
        return override
    for relative in ("Scripts/python.exe", "bin/python"):
        path = repoRoot / ".venv" / relative
        if path.exists():
            return str(path)
    raise SystemExit("No .venv found. Create it first: py -3.13 -m venv .venv, then pip install -r requirements-dev.txt (or set PLINKATHON_PYTHON to a Python that has the project's packages)")


def freePort():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def call(port, method, path, body=None):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None)
    request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=10) as resp:
        return json.loads(resp.read())


def logTail(logFile):
    """The end of the server's output, because the scratch folder that holds the log is gone once the script exits."""
    return Path(logFile.name).read_text(encoding="utf-8", errors="replace")[-2000:]


def startServer(dataDir, port, logFile, codeRoot=repoRoot):
    """codeRoot holds the plinkathon package to run, for a check that needs two versions."""
    env = {**os.environ, "PYTHONPATH": str(codeRoot), "PLINKATHON_DATA": str(dataDir), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0"}
    process = subprocess.Popen([venvPython(), "-m", "plinkathon"], cwd=str(dataDir), env=env, stdout=logFile, stderr=subprocess.STDOUT)
    end = time.time() + startLimitS
    while time.time() < end:
        if process.poll() is not None:
            raise SystemExit("server exited early:\n" + logTail(logFile))
        try:
            call(port, "GET", "/api/health")
            return process
        except OSError:
            time.sleep(0.2)
    stopServer(process)
    raise SystemExit(f"server did not answer /api/health in {startLimitS} seconds:\n" + logTail(logFile))


def stopServer(process):
    """Stop the process this script started (by its handle, so its exact PID), killing it after 10 seconds."""
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def copyPackage(folder, mark, version, ageDays):
    """The package with its own version and a mark in overlay.js. The files are some days old, as in a real download,
    which is what makes a browser trust its cached copy when nothing tells it to ask."""
    shutil.copytree(repoRoot / "plinkathon", folder / "plinkathon", ignore=shutil.ignore_patterns("__pycache__"))
    package = folder / "plinkathon"
    initFile, script = package / "__init__.py", package / "static" / "overlay.js"
    lines = [f'__version__ = "{version}"' if line.startswith("__version__") else line for line in initFile.read_text(encoding="utf-8").splitlines()]
    initFile.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.write_text(script.read_text(encoding="utf-8") + f'\nwindow.pageMark = "{mark}";\n', encoding="utf-8")
    for path in package.rglob("*"):
        os.utime(path, (time.time() - ageDays * 86400,) * 2)
    return folder


def portIsClosed(port):
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) != 0


def writeWav(path, seconds, rate=8000, frequency=440):
    """A 16-bit mono sine wave."""
    frames = int(seconds * rate)
    samples = (int(9000 * math.sin(2 * math.pi * frequency * i / rate)) for i in range(frames))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"".join(struct.pack("<h", s) for s in samples))


# Wraps the Web Audio calls the overlay makes, so a check can see what really started. The overlay
# is not changed for this: it records the duration of each file buffer started, a count of
# oscillators (the synthesized sounds) and the gain value each buffer was connected through.
auditScript = """
window.__audit = { files: [], synth: 0, levels: [] };
const srcStart = AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start = function (...args) {
  window.__audit.files.push(this.buffer ? this.buffer.duration : 0);
  return srcStart.apply(this, args);
};
const oscStart = OscillatorNode.prototype.start;
OscillatorNode.prototype.start = function (...args) {
  window.__audit.synth += 1;
  return oscStart.apply(this, args);
};
const srcConnect = AudioBufferSourceNode.prototype.connect;
AudioBufferSourceNode.prototype.connect = function (destination, ...rest) {
  if (destination instanceof GainNode) window.__audit.levels.push(destination.gain.value);
  return srcConnect.call(this, destination, ...rest);
};
"""


# Counts the overlay's own frame callbacks (the function named frame), so a check can see whether the
# render loop runs while nothing moves. Callbacks from anything else (Playwright's own polling) are not counted.
frameCounterScript = """
window.__frames = 0;
const nativeRaf = window.requestAnimationFrame.bind(window);
window.requestAnimationFrame = (cb) => nativeRaf((t) => { if (cb.name === 'frame') window.__frames += 1; cb(t); });
"""


def launchBrowser(playwright):
    """Chromium that plays audio with no click, as OBS does."""
    return playwright.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
