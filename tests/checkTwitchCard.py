# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the dashboard's Twitch tab. Run it by hand:

    python tests/checkTwitchCard.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Nothing here reaches Twitch. The connect and disconnect routes are answered by stubs installed
before the first page load, and status answers come from the real server only while the script
says so. The script never saves a Client ID together with tokens, so the real server stays off
and makes no Twitch request.

Checks: the tab and the card's first states against the real status route, then every state of the
UI-SPEC state table against stubbed answers, the Twitch pill, the Disconnect dialog, the gap note,
and screenshots at 1280 and 560 px for the owner's visual check.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkTwitchFlow import checkLoginFlow
from checkTwitchShots import checkDirtyDot, checkShots
from checkTwitchStates import checkDisconnect, checkGap, checkPill, checkPopulated, checkRowAndPrimary
from checkTwitchStub import TwitchStub, clientId, connectButton, newPage, openTwitch, placeholder, showsStatus, statusWords


def checkFirstStates(page, port):
    """Against the real server: no Client ID saved, then one saved."""
    openTwitch(page, port)
    ids = page.eval_on_selector_all("#tabs button", "(els) => els.map((e) => e.id)")
    report("the Twitch tab sits right after the events tab", "tab-twitch" in ids and ids.index("tab-twitch") == ids.index("tab-events") + 1, f"ids={ids}")
    report("the tab reads Twitch", page.inner_text("#tab-twitch").strip() == "Twitch")
    report("with no Client ID the card says Not set up", showsStatus(page, "Not set up"), statusWords(page))
    describedBy = connectButton(page).get_attribute("aria-describedby")
    bodyText = page.evaluate("(id) => document.getElementById(id)?.textContent || ''", describedBy)
    report("Connect Twitch is disabled and described by the body", connectButton(page).is_disabled() and bodyText.startswith("Twitch needs a Client ID"), f"describedBy={describedBy} body={bodyText[:40]}")
    href = page.locator("#twitchBody a").get_attribute("href")
    report("the guide link is https and ends at the Twitch guide page", bool(href) and href.startswith("https://") and href.endswith("/blob/main/docs/guide/twitch.md"), f"href={href}")
    report("the Client ID input shows the schema's placeholder", page.get_attribute("#f-twitch-clientId", "placeholder") == placeholder)
    report("the pill reads Twitch off", page.inner_text("#twitchPill .pillText") == "Twitch off")
    page.fill("#f-twitch-clientId", clientId)
    page.click("#saveBtn")
    page.wait_for_function("() => document.getElementById('toast').textContent.includes('Settings saved')", timeout=10000)
    report("after Save the card says Not connected and Connect Twitch is enabled", showsStatus(page, "Not connected") and connectButton(page).is_enabled(), statusWords(page))


def runChecks(port, shotsDir):
    from playwright.sync_api import sync_playwright

    stub = TwitchStub()
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = newPage(browser, stub)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        checkFirstStates(page, port)
        checkLoginFlow(page, port, stub)
        checkPopulated(page, port, stub)
        checkPill(page, port, stub)
        checkDisconnect(page, port, stub)
        checkGap(page, port, stub)
        checkRowAndPrimary(page, port, stub)
        checkDirtyDot(page, port, stub)
        checkShots(page, port, stub, shotsDir)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonTwitchShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir()
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, shotsDir)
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
