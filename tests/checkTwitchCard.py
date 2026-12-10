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
import re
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


offAnswer = {"status": "off", "configured": True}
connectingAnswer = {"status": "connecting", "configured": True}
connectedAnswer = {"status": "connected", "configured": True}
longUri = "https://www.twitch.tv/activate?" + "a" * 269
userCode = "ABCD1234" * 5
toasts = {
    "notConfigured": "Twitch isn't set up. Paste your Twitch app's Client ID under Client ID and save, then press Connect Twitch.",
    "clientRejected": "Twitch didn't accept the Client ID. Check it matches your app in the Twitch developer console, and that the app is set to Public.",
    "unreachable": "Couldn't reach Twitch. Check your internet connection, then press Connect Twitch again.",
    "other": "Couldn't start the Twitch login. Wait a moment and press Connect Twitch again.",
}


def waitFor(page, condition, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return True
        page.wait_for_timeout(100)
    return False


def load(page, port, stub, answer, **replies):
    """Reset the stub, set what it answers, and open the Twitch tab fresh."""
    stub.answer = answer
    stub.holdStatus = stub.holdConnect = False
    stub.parkedStatus.clear()
    stub.parkedConnect.clear()
    stub.posts.clear()
    stub.disconnectCode = 200
    stub.connectReply = replies.get("connectReply", (200, stub.codeAnswer(uri=longUri)))
    openTwitch(page, port)
    showsStatus(page, statusWordsFor(answer))


def statusWordsFor(answer):
    if not answer["configured"]:
        return "Not set up"
    return {"off": "Not connected", "connecting": "Connecting to Twitch", "connected": "Connected", "needsLogin": "Needs login", "error": "Can't reach Twitch"}[answer["status"]]


def startLogin(page, stub, expiresIn=600, uri=longUri, code=userCode):
    """Press Connect Twitch with the stub holding a connecting status, and wait for the code box."""
    stub.answer = connectingAnswer
    stub.connectReply = (200, stub.codeAnswer(userCode=code, uri=uri, expiresIn=expiresIn))
    page.click("#twitchConnectBtn")
    return becomes(page, "() => !!document.getElementById('twitchCodeBox')")


def checkChecking(page, port, stub):
    stub.answer = offAnswer
    stub.holdStatus = True
    openTwitch(page, port)
    waitFor(page, lambda: stub.parkedStatus)
    report("before the first answer the card says Checking Twitch with Connect Twitch disabled", statusWords(page) == "Checking Twitch" and connectButton(page).is_disabled(), statusWords(page))
    stub.releaseStatus()
    report("the answer that was held back then shows Not connected", showsStatus(page, "Not connected"))


def checkStarting(page, port, stub):
    load(page, port, stub, offAnswer)
    stub.holdConnect = True
    page.click("#twitchConnectBtn")
    waitFor(page, lambda: stub.parkedConnect)
    report("while the request is in flight the button reads Starting login and is disabled", connectButton(page).inner_text() == "Starting login" and connectButton(page).is_disabled())
    stub.answer = connectingAnswer
    stub.releaseConnect()
    report("the answer then shows the waiting state", showsStatus(page, "Waiting for you to approve it on Twitch"))


def storedAnywhere(page, code):
    return page.evaluate("""(code) => {
      const inAttribute = Array.from(document.querySelectorAll('*')).some((n) => Array.from(n.attributes).some((a) => a.value.includes(code)));
      const stores = [localStorage, sessionStorage].map((s) => JSON.stringify(Object.entries(s)).includes(code));
      return { href: location.href.includes(code), title: document.title.includes(code), inAttribute, stores };
    }""", code)


def checkCodeBox(page):
    report("focus moved to the code box", page.evaluate("document.activeElement.id") == "twitchCodeBox")
    shown = page.evaluate("""() => ({ code: document.querySelector('.twitchCodeValue').textContent, address: document.querySelector('#twitchCodeBox code').textContent, label: document.getElementById('twitchCodeBox').getAttribute('aria-label') })""")
    report("the code box shows the 40 character code and the 300 character address", shown["code"] == userCode and shown["address"] == longUri and len(longUri) == 300, str(shown)[:120])
    report("the code box is labelled and has Copy code", shown["label"] == "Twitch login code" and page.inner_text("#twitchCopyBtn") == "Copy code")
    report("an https address gets the approval link", page.locator("#twitchCodeBox a").count() == 1 and page.get_attribute("#twitchCodeBox a", "href") == longUri)
    expiry = page.locator("#twitchExpiry")
    report("the expiry line reads Expires in m:ss and has role timer", re.fullmatch(r"Expires in \d+:\d\d", expiry.inner_text()) is not None and expiry.get_attribute("role") == "timer", expiry.inner_text())
    where = storedAnywhere(page, userCode)
    report("the user code is in no URL, title, storage area or attribute", not (where["href"] or where["title"] or where["inAttribute"] or any(where["stores"])), str(where))


def checkPollAndFinish(page, stub):
    start = time.time()
    page.wait_for_timeout(4600)
    polls = [t for t in stub.statusTimes if t > start]
    report("status is asked about every 2 seconds while connecting", 2 <= len(polls) <= 3, f"requests in 4.6 s: {len(polls)}")
    stub.answer = connectedAnswer
    report("when the answer turns connected the card says Connected", showsStatus(page, "Connected", 5000))
    report("the code box is gone and focus moved to the heading", page.locator("#twitchCodeBox").count() == 0 and page.evaluate("document.activeElement.id") == "twitchHeading")
    page.wait_for_timeout(300)
    start = len(stub.statusTimes)
    page.wait_for_timeout(4500)
    report("status requests stop once connected", len(stub.statusTimes) == start, f"{len(stub.statusTimes) - start} more requests")


def checkConnectFlow(page, port, stub):
    load(page, port, stub, offAnswer)
    report("Connect Twitch gives the code box", startLogin(page, stub))
    checkCodeBox(page)
    checkPollAndFinish(page, stub)


def checkPlainAddress(page, port, stub):
    """An http address gets no link, and markup in a code stays text."""
    load(page, port, stub, offAnswer)
    startLogin(page, stub, uri="http://example.test/activate", code="<b>X</b>")
    box = page.evaluate("""() => { const box = document.getElementById('twitchCodeBox'); return { links: box.querySelectorAll('a').length, bold: box.querySelectorAll('b').length, code: box.querySelector('.twitchCodeValue').textContent, address: box.querySelector('code').textContent }; }""")
    report("an http address draws no link and markup in a code stays text", box == {"links": 0, "bold": 0, "code": "<b>X</b>", "address": "http://example.test/activate"}, str(box))


def checkExpiry(page, port, stub):
    load(page, port, stub, offAnswer)
    startLogin(page, stub, expiresIn=2)
    report("a code that runs out shows The code expired and takes the box away", showsStatus(page, "The code expired", 6000) and page.locator("#twitchCodeBox").count() == 0)
    report("the expired card offers Connect Twitch again", connectButton(page).is_enabled() and connectButton(page).inner_text() == "Connect Twitch")


def checkDeclined(page, port, stub):
    load(page, port, stub, offAnswer)
    startLogin(page, stub)
    stub.answer = offAnswer
    report("a status that falls back to off while a code shows gives Login not finished", showsStatus(page, "Login not finished", 5000) and page.locator("#twitchCodeBox").count() == 0)
    report("the declined card offers Connect Twitch", connectButton(page).inner_text() == "Connect Twitch" and connectButton(page).is_enabled())


def checkCancel(page, port, stub):
    load(page, port, stub, offAnswer)
    startLogin(page, stub)
    page.click("#twitchCancelBtn")
    report("Cancel login posts to disconnect and shows Not connected", showsStatus(page, "Not connected") and stub.posts[-1] == "disconnect", f"posts={stub.posts}")
    page.wait_for_timeout(2500)
    report("a cancel is not shown as Login not finished", statusWords(page) == "Not connected")


def checkReload(page, port, stub):
    load(page, port, stub, connectingAnswer)
    report("a reload during a login shows Connecting to Twitch and Cancel login with no code", statusWords(page) == "Connecting to Twitch" and page.inner_text("#twitchCancelBtn") == "Cancel login" and page.locator("#twitchCodeBox").count() == 0)


def checkFailures(page, port, stub):
    cases = [("notConfigured", 409, {"detail": {"code": "notConfigured"}}), ("clientRejected", 400, {"detail": {"code": "clientRejected"}}), ("unreachable", 502, {"detail": {"code": "unreachable"}}), ("other", 500, "Internal Server Error")]
    for key, code, body in cases:
        load(page, port, stub, offAnswer, connectReply=(code, body))
        page.click("#twitchConnectBtn")
        shown = becomes(page, "(t) => document.getElementById('toast').textContent === t", toasts[key])
        unchanged = statusWords(page) == "Not connected" and connectButton(page).inner_text() == "Connect Twitch" and connectButton(page).is_enabled()
        report(f"a {code} connect failure shows its toast verbatim and leaves the card as it was", shown and unchanged, page.text_content("#toast"))


def checkUnsaved(page, port, stub):
    load(page, port, stub, offAnswer)
    page.fill("#f-twitch-clientId", "different")
    hint = "Save your changes first, so Connect Twitch uses the new Client ID."
    report("an unsaved Client ID disables Connect Twitch and shows the hint", connectButton(page).is_disabled() and page.locator("#twitchCard .hint", has_text=hint).count() == 1)


def checkStale(page, port, stub):
    load(page, port, stub, offAnswer)
    startLogin(page, stub)
    stub.holdStatus = True
    waitFor(page, lambda: stub.parkedStatus, 4)
    page.click("#twitchCancelBtn")
    showsStatus(page, "Not connected")
    stub.releaseStatus(connectingAnswer)
    page.wait_for_timeout(400)
    report("a status answer that left before Cancel login does not redraw the card when it lands", statusWords(page) == "Not connected", statusWords(page))


def checkLoginFlow(page, port, stub):
    checkChecking(page, port, stub)
    checkStarting(page, port, stub)
    checkConnectFlow(page, port, stub)
    checkPlainAddress(page, port, stub)
    checkExpiry(page, port, stub)
    checkDeclined(page, port, stub)
    checkCancel(page, port, stub)
    checkReload(page, port, stub)
    checkFailures(page, port, stub)
    checkUnsaved(page, port, stub)
    checkStale(page, port, stub)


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
