# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the slot table's effects rows on the dashboard's Board tab. Run it by hand:

    python tests/checkSlotTable.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: "Show effects" opens a detail row under a slot and "Hide effects" closes it, a landing
sound typed there is saved on the slot, and the page raises no error. Screenshots for the owner's
visual check go in the shots folder.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer, writeWav

boardTab = "#tab-board"
landField = "slot-0-landSound"


def waitFor(page, expression, arg=None, timeout=8000):
    """True when the expression became truthy in the page, False when it did not in time."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=timeout)
        return True
    except Exception:
        return False


def toggleOf(page, number, verb):
    return page.locator(f'button[aria-label="{verb} effects for slot {number}"]')


def savedSlot(port, index):
    return call(port, "GET", "/api/settings")["board"]["slots"][index]


def saveAndWait(page):
    page.click("#saveBtn")
    return waitFor(page, "document.getElementById('toast').textContent.includes('Settings saved')")


def openBoard(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector(boardTab)
    page.wait_for_selector(".slotTable")


def checkToggle(page):
    show = toggleOf(page, 1, "Show")
    before = show.get_attribute("aria-expanded")
    controls = show.get_attribute("aria-controls")
    show.click()
    isRowShown = page.locator("#slotDetail-0").is_visible()
    hide = toggleOf(page, 1, "Hide")
    after = hide.get_attribute("aria-expanded") if hide.count() else None
    label = hide.inner_text() if hide.count() else None
    report("Show effects opens the detail row and the button becomes Hide effects", before == "false" and controls == "slotDetail-0" and isRowShown and after == "true" and label == "Hide effects", f"before={before} controls={controls} shown={isRowShown} after={after} label={label}")


def checkLandSoundSaved(page, port):
    page.fill(f"#{landField}", "tick.wav")
    isFound = waitFor(page, "(id) => document.getElementById(id).closest('.soundControl').querySelector('.soundStatusText').textContent === 'Found in data/sounds'", landField, 4000)
    isBarShown = page.locator("#saveBar").is_visible()
    isSaved = saveAndWait(page)
    stored = savedSlot(port, 0)["landSound"]
    report("a landing sound typed in the detail row is found, marks the settings unsaved and is saved on the slot", isFound and isBarShown and isSaved and stored == "tick.wav", f"found={isFound} bar={isBarShown} saved={isSaved} stored={stored!r}")


def runChecks(port):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openBoard(page, port)
        checkToggle(page)
        checkLandSoundSaved(page, port)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonSlotShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        soundsDir = dataDir / "sounds"
        soundsDir.mkdir(parents=True)
        writeWav(soundsDir / "tick.wav", 0.1)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"screenshots: {shotsDir}")
    finish()


if __name__ == "__main__":
    sys.exit(main())
