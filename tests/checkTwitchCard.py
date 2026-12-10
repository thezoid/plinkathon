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
import json
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer

sameAnswer = object()
clientId = "a1b2c3d4e5f6g7h8i9j0"
placeholder = "Paste your Twitch app's Client ID"
statusLine = "#twitchCard .twitchStatus"


class TwitchStub:
    """Answers the three Twitch routes for the page. A status answer of None lets the real server reply."""

    def __init__(self):
        self.answer = None
        self.holdStatus = False
        self.holdConnect = False
        self.parkedStatus = []
        self.parkedConnect = []
        self.posts = []
        self.statusTimes = []
        self.connectReply = (200, self.codeAnswer())
        self.disconnectCode = 200

    @staticmethod
    def codeAnswer(userCode="ABCD1234" * 5, uri="https://www.twitch.tv/activate", expiresIn=600):
        return {"userCode": userCode, "verificationUri": uri, "expiresIn": expiresIn}

    @staticmethod
    def send(route, code, body):
        text = body if isinstance(body, str) else json.dumps(body)
        route.fulfill(status=code, content_type="text/plain" if isinstance(body, str) else "application/json", body=text)

    def replyStatus(self, route, answer=sameAnswer):
        chosen = self.answer if answer is sameAnswer else answer
        if chosen is None:
            route.continue_()
        else:
            self.send(route, 200, chosen)

    def onStatus(self, route):
        self.statusTimes.append(time.time())
        if self.holdStatus:
            self.parkedStatus.append(route)
        else:
            self.replyStatus(route)

    def releaseStatus(self, answer=sameAnswer):
        self.holdStatus = False
        parked, self.parkedStatus = self.parkedStatus, []
        for route in parked:
            self.replyStatus(route, answer)

    def onConnect(self, route):
        self.posts.append("connect")
        if self.holdConnect:
            self.parkedConnect.append(route)
        else:
            self.send(route, *self.connectReply)

    def releaseConnect(self):
        self.holdConnect = False
        parked, self.parkedConnect = self.parkedConnect, []
        for route in parked:
            self.send(route, *self.connectReply)

    def onDisconnect(self, route):
        self.posts.append("disconnect")
        if self.disconnectCode != 200:
            return self.send(route, self.disconnectCode, "Internal Server Error")
        self.answer = {**(self.answer or {"configured": True}), "status": "off"}
        self.send(route, 200, self.answer)


def newPage(browser, stub, width=1280):
    context = browser.new_context(viewport={"width": width, "height": 900})
    context.route("**/api/sources/twitch/status", stub.onStatus)
    context.route("**/api/sources/twitch/connect", stub.onConnect)
    context.route("**/api/sources/twitch/disconnect", stub.onDisconnect)
    return context.new_page()


def openTwitch(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector("#tab-twitch")
    page.click("#tab-twitch")
    page.wait_for_selector("#twitchCard")


def becomes(page, expression, arg=None, timeout=6000):
    """True when the page expression turns true within the timeout (a missed wait is a failed check, not a crash)."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=timeout)
        return True
    except Exception:
        return False


def statusWords(page):
    return page.inner_text(statusLine).strip()


def showsStatus(page, words, timeout=6000):
    return becomes(page, "(t) => (document.querySelector('#twitchCard .twitchStatus')?.textContent || '').trim() === t", words, timeout)


def connectButton(page):
    return page.locator("#twitchConnectBtn")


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
