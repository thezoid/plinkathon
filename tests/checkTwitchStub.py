# SPDX-License-Identifier: AGPL-3.0-or-later
"""Helpers shared by the Twitch tab browser checks (checkTwitchCard.py and the scripts it imports): the stub that
stands in for the three Twitch routes, the canned status answers, and small page helpers. Not a pytest file."""

import json
import time

from checkHarness import report  # noqa: F401  (re-exported so the scripts import one place)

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
        self.failStatus = False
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
        if self.failStatus:
            self.send(route, 500, "Internal Server Error")
        elif self.holdStatus:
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


offAnswer = {"status": "off", "configured": True}
connectingAnswer = {"status": "connecting", "configured": True}
connectedAnswer = {"status": "connected", "configured": True}
needsLoginAnswer = {"status": "needsLogin", "configured": True}
errorAnswer = {"status": "error", "configured": True}
notSetUpAnswer = {"status": "off", "configured": False}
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
