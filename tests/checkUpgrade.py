# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pages that stay open while Plinkathon is upgraded, and the OBS tab's problem lines, in headless Chromium.

Run: python tests/checkUpgrade.py [folder for the screenshots]

Two copies of the package with different versions run one after the other on one port and one data folder. The script
never refreshes the overlay. The OBS part runs against tests/fakeobs.py, not OBS: tests/checkObs.py does that.
"""

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from checkHarness import call, finish, freePort, launchBrowser, repoRoot, report, startServer, stopServer
from fakeobs import ThreadedObs

day = 86400


def makeCopy(folder, mark, version, ageDays):
    """The package with its own version and a mark in overlay.js. The files are some days old, as in a real download,
    which is what makes a browser trust its cached copy when nothing tells it to ask."""
    shutil.copytree(repoRoot / "plinkathon", folder / "plinkathon", ignore=shutil.ignore_patterns("__pycache__"))
    package = folder / "plinkathon"
    initFile, script = package / "__init__.py", package / "static" / "overlay.js"
    lines = [f'__version__ = "{version}"' if line.startswith("__version__") else line for line in initFile.read_text(encoding="utf-8").splitlines()]
    initFile.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.write_text(script.read_text(encoding="utf-8") + f'\nwindow.pageMark = "{mark}";\n', encoding="utf-8")
    for path in package.rglob("*"):
        os.utime(path, (time.time() - ageDays * day,) * 2)
    return folder


def waitUntil(check, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.1)
    return False


class Upgrader:
    """The one server of this script, restarted with another copy of the code."""

    def __init__(self, dataDir, logFile):
        self.dataDir, self.logFile, self.port, self.process = dataDir, logFile, freePort(), None

    def run(self, codeRoot):
        self.stop()
        self.process = startServer(self.dataDir, self.port, self.logFile, codeRoot)

    def stop(self):
        if self.process:
            stopServer(self.process)
            self.process = None

    def status(self):
        return call(self.port, "GET", "/api/public")["status"]


def checkOverlay(browser, server, old, new):
    page = browser.new_page()
    loads = []
    page.on("load", lambda: loads.append(1))
    page.goto(f"http://127.0.0.1:{server.port}/overlay")
    mark = lambda: page.evaluate("window.pageMark")
    isBack = lambda: server.status()["overlays"] == 1
    page.wait_for_function("window.pageMark === 'old'")
    waitUntil(isBack)

    server.run(old)
    waitUntil(isBack)
    page.wait_for_timeout(1500)
    report("a restart of the same version does not reload the overlay", isBack() and len(loads) == 1 and mark() == "old", f"loads={len(loads)} mark={mark()}")

    server.run(new)
    try:
        page.wait_for_function("window.pageMark === 'new'", timeout=20000)
    except Exception:
        pass  # the report below says what the page runs instead
    waitUntil(isBack)
    page.wait_for_timeout(5000)  # two reconnect delays, so a reload loop would show
    report("an open overlay runs the new version after an upgrade, with one reload and no refresh by hand", mark() == "new" and len(loads) == 2, f"loads={len(loads)} mark={mark()}")
    page.close()


def checkDashboard(browser, server, new):
    page = browser.new_page()
    loads = []
    page.on("framenavigated", lambda frame: loads.append(frame.url))
    page.goto(f"http://127.0.0.1:{server.port}/dashboard")
    page.wait_for_selector("#panel-board input")
    page.wait_for_timeout(1000)
    box = page.locator("#panel-board input[type=number]").first
    box.fill("7")
    before = len(loads)
    server.run(new)
    waitUntil(lambda: server.status()["dashboards"] == 1)
    page.wait_for_timeout(3000)
    report("an upgrade reloads neither the dashboard nor its preview, and an unsaved change stays", len(loads) == before and box.input_value() == "7", f"navigations={len(loads) - before} value={box.input_value()}")
    page.close()


def saveObs(server, **settings):
    call(server.port, "PUT", "/api/settings", {"obs": {"enabled": True, "password": "hunter2", **settings}})


def checkObsTab(browser, server, shotsDir):
    page = browser.new_page(viewport={"width": 1280, "height": 1000})
    lines = lambda: page.locator("#obsProblems li").all_text_contents()
    pill = lambda: page.locator("#obsPill .pillText").text_content()
    with ThreadedObs() as fake:
        saveObs(server, port=fake.port, lastDropTextSource="<b>Lst drop</b>", dropMediaSource="Clip")
        page.goto(f"http://127.0.0.1:{server.port}/dashboard")
        page.click("#tab-obs")
        wanted = ['OBS has no source named "<b>Lst drop</b>". Press Fetch OBS sources and pick it from the list.']
        waitUntil(lambda: lines() == wanted)
        report("the OBS tab names a source OBS doesn't have, as plain text, before anything lands", lines() == wanted, f"lines={lines()}")
        page.locator("#obsStatusLine").scroll_into_view_if_needed()
        page.screenshot(path=str(shotsDir / "obsProblem1280.png"))
        fake.inputs.append("<b>Lst drop</b>")
        page.click("button:has-text('Fetch OBS sources')")
        waitUntil(lambda: lines() == [])
        report("Fetch OBS sources takes the line away once the source is there", lines() == [], f"lines={lines()}")
        fake.failures["GetInputList"] = (207, "OBS is not ready to perform the request.")
        page.click("button:has-text('Fetch OBS sources')")
        waitUntil(lambda: "didn't send its sources" in page.text_content("#toast"))
        report("no list from OBS gives a readable message", "didn't send its sources" in page.text_content("#toast"), page.text_content("#toast"))
        logins = fake.logins
        saveObs(server, port=fake.port, password="wrong")
        waitUntil(lambda: pill() == "Check the OBS password")
        page.wait_for_timeout(6000)  # one retry delay
        report("a refused password says so in the top bar and is tried once", pill() == "Check the OBS password" and fake.logins == logins + 1, f"pill={pill()} logins={fake.logins - logins}")
        page.screenshot(path=str(shotsDir / "obsPassword1280.png"))
    page.close()


def main():
    shotsDir = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="plinkathonShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        folder = Path(temp)
        (folder / "data").mkdir()
        old, new = makeCopy(folder / "old", "old", "0.0.1", 10), makeCopy(folder / "new", "new", "0.0.2", 9)
        with open(folder / "server.log", "wb") as logFile, sync_playwright() as playwright:
            server, browser = Upgrader(folder / "data", logFile), launchBrowser(playwright)
            try:
                server.run(old)
                checkOverlay(browser, server, old, new)
                server.run(old)
                checkDashboard(browser, server, new)
                checkObsTab(browser, server, shotsDir)
            finally:
                browser.close()
                server.stop()
    print(f"screenshots in {shotsDir}")
    finish()


if __name__ == "__main__":
    main()
