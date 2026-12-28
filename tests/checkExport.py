# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted browser check of Export and Import in the real dashboard. Run it by hand:

    python tests/checkExport.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
The server it starts uses the project .venv Python (or PLINKATHON_PYTHON), a scratch data folder
and a free port, and is always stopped at the end.

Checks: an export holds no secret and no header value but keeps header names and the URL, the
message warns about keys, the exported file imports and saves with this PC's secrets unchanged,
a hand-made file cannot replace those secrets or send the OBS password to another address, a file with
settings the form cannot show changes nothing, an output with no headers key imports as an empty
box, and an outputs list that is not a list is refused without emptying the current outputs.
"""

import json
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, portIsClosed, report, startServer, stopServer

marker = "fake-header-value-7431"
obsPassword = "fake-obs-password-5521"
outputUrl = "http://127.0.0.1:9/hook?key=fake-url-key"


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


def checkForeignSecrets(page, port, folder, before):
    """A file made by hand can hold secrets. An import must not swap them for the ones on this PC."""
    planted = {"events": {"secondsPerSub": 77}, "access": {"apiToken": "fake-planted-token"}, "twitch": {"clientId": "fakeOtherClientId"}, "obs": {"password": "fake-planted-password", "host": "198.51.100.7", "port": 4460}, "outputs": {"signingSecret": "fake-planted-secret"}}
    foreign = Path(folder) / "foreign.json"
    foreign.write_text(json.dumps(planted), encoding="utf-8")
    page.reload()
    page.wait_for_selector("#tab-outputs")
    page.set_input_files("#importFile", str(foreign))
    message = waitForToast(page, "Imported")
    report("an import with secrets says they were left out", "keeps its own token and passwords, its own OBS host and port, and its own Twitch Client ID." in message, message)
    page.click("#saveBtn")
    waitForToast(page, "Settings saved")
    after = call(port, "GET", "/api/settings")
    report("an import with secrets keeps this PC's own", secretsOf(after) == secretsOf(before), "token, secret or password changed")
    report("an import can't send the OBS password somewhere else", [after["obs"][k] for k in ("host", "port")] == [before["obs"][k] for k in ("host", "port")], f"{after['obs']['host']}:{after['obs']['port']}")
    report("an import can't sign Twitch out", after["twitch"]["clientId"] == before["twitch"]["clientId"], after["twitch"]["clientId"])
    report("the rest of that file is imported", after["events"]["secondsPerSub"] == 77, after["events"]["secondsPerSub"])


def checkMoveTwitch(page, port, folder):
    """On a PC that never had a Twitch Client ID, the one in the file is the one to use, also when a wrong file came first."""
    call(port, "PUT", "/api/settings", {"twitch": {"clientId": ""}})
    moved = Path(folder) / "moved.json"
    moved.write_text(json.dumps({"twitch": {"clientId": "fakeMovedClientId"}}), encoding="utf-8")
    page.reload()
    page.wait_for_selector("#tab-outputs")
    wrong = Path(folder) / "wrong.json"
    wrong.write_text(json.dumps({"twitch": {"clientId": "fakeWrongClientId"}, "events": {"secondsPerSub": 66}}), encoding="utf-8")
    page.set_input_files("#importFile", str(wrong))
    waitForToast(page, "Imported 2 sections")
    page.set_input_files("#importFile", str(moved))
    message = waitForToast(page, "Imported 1 section.")
    report("a new PC takes the Twitch Client ID from the file", page.evaluate("ui.draft.twitch.clientId") == "fakeMovedClientId" and "keeps" not in message, message)
    call(port, "PUT", "/api/settings", {"twitch": {"clientId": "fakeOwnClientId"}})
    page.reload()
    page.wait_for_selector("#tab-outputs")
    page.evaluate("ui.draft.twitch.clientId = ''")
    page.set_input_files("#importFile", str(moved))
    message = waitForToast(page, "Imported 1 section.")
    report("an emptied Client ID field takes the one from the file", page.evaluate("ui.draft.twitch.clientId") == "fakeMovedClientId" and "keeps" not in message, message)


def checkUnshowable(page, folder):
    """Valid JSON with values the form can't draw, which used to leave half a form."""
    odd = Path(folder) / "odd.json"
    odd.write_text(json.dumps({"events": {"secondsPerSub": 55}, "board": {"slots": "nine"}}), encoding="utf-8")
    page.reload()
    page.wait_for_selector("#tab-outputs")
    tabs = page.locator("#tabs button").count()
    page.set_input_files("#importFile", str(odd))
    message = waitForToast(page, "Nothing was imported")
    isWhole = page.locator("#tabs button").count() == tabs and page.locator("#saveBar").is_hidden()
    report("a file with settings the form can't show changes nothing", isWhole and page.evaluate("ui.draft.events.secondsPerSub") != 55, message)


def runChecks(port, folder):
    from playwright.sync_api import sync_playwright

    before = call(port, "PUT", "/api/settings", {"obs": {"password": obsPassword}, "twitch": {"clientId": "fakeOwnClientId"}, "outputs": {"targets": [{"name": "Timer", "url": outputUrl, "headers": f"Authorization: Bearer {marker}"}]}})
    pageErrors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(accept_downloads=True)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/dashboard")
        page.wait_for_selector("#tab-outputs")
        path = checkExport(page, port, folder, before)
        checkImportAndSave(page, port, path, before)
        checkForeignSecrets(page, port, folder, before)
        checkMoveTwitch(page, port, folder)
        checkUnshowable(page, folder)
        checkMissingHeadersKey(page, path, folder)
        checkBadTargets(page, folder)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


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
    finish()


if __name__ == "__main__":
    main()
