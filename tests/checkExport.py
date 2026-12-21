# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted browser check of Export and Import in the real dashboard. Run it by hand:

    python tests/checkExport.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
The server it starts uses the project .venv Python, a scratch data folder and a free port,
and is always stopped at the end.

Checks: an export holds no secret and no header value but keeps header names and the URL, the
message warns about keys, the exported file imports and saves with this PC's secrets unchanged,
an output with no headers key imports as an empty box, and an outputs list that is not a list
is refused without emptying the current outputs.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

repoRoot = Path(__file__).resolve().parent.parent
marker = "fake-header-value-7431"
obsPassword = "fake-obs-password-5521"
outputUrl = "http://127.0.0.1:9/hook?key=fake-url-key"
startLimitS = 90  # a ceiling, not a target: see startLimitS in conftest.py
failures = []


def report(name, passed, detail=""):
    print(f"{'ok  ' if passed else 'FAIL'} {name}" + ("" if passed else f": {detail}"))
    if not passed:
        failures.append(name)


def venvPython():
    for relative in ("Scripts/python.exe", "bin/python"):
        path = repoRoot / ".venv" / relative
        if path.exists():
            return str(path)
    raise SystemExit("No .venv found. Create it first: py -3.13 -m venv .venv, then pip install -r requirements-dev.txt")


def freePort():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def call(port, method, path, body=None):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=json.dumps(body).encode() if body is not None else None)
    request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=5) as resp:
        return json.loads(resp.read())


def logTail(logFile):
    """The end of the server's output, because the scratch folder that holds the log is gone once the script exits."""
    return Path(logFile.name).read_text(encoding="utf-8", errors="replace")[-2000:]


def startServer(dataDir, port, logFile):
    env = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_DATA": str(dataDir), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0"}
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
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def secretsOf(settings):
    return [settings["access"]["apiToken"], settings["outputs"]["signingSecret"], settings["obs"]["password"]]


def headersBox(page):
    page.click("#tab-outputs")
    return page.locator('[id="f-outputs.targets-0-headers"]')


def waitForToast(page, text):
    page.wait_for_function("(t) => document.getElementById('toast').textContent.includes(t)", arg=text, timeout=10000)
    return page.inner_text("#toast")


def exportFile(page, folder):
    with page.expect_download() as info:
        page.click("#exportBtn")
    path = Path(folder) / "export.json"
    info.value.save_as(str(path))
    return path, waitForToast(page, "may hold keys")


def checkExport(page, port, folder, before):
    path, message = exportFile(page, folder)
    text = path.read_text(encoding="utf-8")
    report("export holds no secret or header value", not any(v in text for v in [marker, *secretsOf(before)]))
    report("export keeps header names and the URL", "Authorization:" in text and outputUrl in text, text[:200])
    report("export message warns about keys", "may hold keys" in message, message)
    return path


def checkImportAndSave(page, port, path, before):
    page.reload()
    page.wait_for_selector("#tab-outputs")
    page.set_input_files("#importFile", str(path))
    message = waitForToast(page, "Imported")
    report("import asks for header values", "Fill in the header values" in message, message)
    page.click("#saveBtn")
    waitForToast(page, "Settings saved")
    after = call(port, "GET", "/api/settings")
    report("secrets unchanged after import and save", secretsOf(after) == secretsOf(before), "token, secret or password changed")
    report("saved header has the name and no value", after["outputs"]["targets"][0]["headers"] == "Authorization:", after["outputs"]["targets"][0]["headers"])


def checkMissingHeadersKey(page, path, folder):
    data = json.loads(path.read_text(encoding="utf-8"))
    for target in data["outputs"]["targets"]:
        target.pop("headers", None)
    trimmed = Path(folder) / "noHeaders.json"
    trimmed.write_text(json.dumps(data), encoding="utf-8")
    page.reload()
    page.wait_for_selector("#tab-outputs")
    page.set_input_files("#importFile", str(trimmed))
    waitForToast(page, "Imported")
    value = headersBox(page).input_value()
    report("output without a headers key imports as an empty box", value == "", repr(value))


def checkBadTargets(page, folder):
    cases = [("not a list", None), ("a list with no objects", [1, "x", None])]
    for label, targets in cases:
        bad = Path(folder) / "badTargets.json"
        bad.write_text(json.dumps({"outputs": {"targets": targets}}), encoding="utf-8")
        page.reload()
        page.wait_for_selector("#tab-outputs")
        page.set_input_files("#importFile", str(bad))
        message = waitForToast(page, "isn't valid")
        report(f"import with an outputs list that is {label} says so", "current outputs were kept" in message, message)
        page.click("#tab-outputs")
        report(f"outputs list that is {label} keeps the current output", page.locator('[id="f-outputs.targets-0-url"]').input_value() == outputUrl)
    mixed = Path(folder) / "mixedTargets.json"
    mixed.write_text(json.dumps({"outputs": {"targets": [{"name": "Kept", "url": outputUrl}, 5, ["x"]]}}), encoding="utf-8")
    page.reload()
    page.wait_for_selector("#tab-outputs")
    page.set_input_files("#importFile", str(mixed))
    message = waitForToast(page, "were skipped")
    report("import with some bad outputs says they were skipped", "weren't valid" in message, message)
    page.click("#tab-outputs")
    report("import with some bad outputs keeps the good one", page.locator('[id="f-outputs.targets-0-name"]').input_value() == "Kept")


def runChecks(port, folder):
    from playwright.sync_api import sync_playwright

    before = call(port, "PUT", "/api/settings", {"obs": {"password": obsPassword}, "outputs": {"targets": [{"name": "Timer", "url": outputUrl, "headers": f"Authorization: Bearer {marker}"}]}})
    pageErrors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(accept_downloads=True)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/dashboard")
        page.wait_for_selector("#tab-outputs")
        path = checkExport(page, port, folder, before)
        checkImportAndSave(page, port, path, before)
        checkMissingHeadersKey(page, path, folder)
        checkBadTargets(page, folder)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def portIsClosed(port):
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) != 0


def main():
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir()
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, folder)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
