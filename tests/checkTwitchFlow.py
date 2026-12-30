# SPDX-License-Identifier: AGPL-3.0-or-later
"""The login flow checks for the Twitch card: Checking, Starting login, the code box, the poll, expiry, decline,
cancel, reload, every connect failure, the unsaved hint and late status answers. Not a pytest file."""

import re
import time

from checkHarness import report
from checkTwitchStub import (
    becomes, connectButton, connectedAnswer, connectingAnswer, load, offAnswer, openTwitch, showsStatus, startLogin,
    statusWords, toasts, userCode, longUri, waitFor,
)


def checkChecking(page, port, stub):
    stub.answer = offAnswer
    stub.holdStatus = True
    openTwitch(page, port)
    waitFor(page, lambda: stub.parkedStatus)
    report("before the first answer the card says Checking Twitch with Connect Twitch disabled", statusWords(page) == "Checking Twitch" and connectButton(page).is_disabled(), statusWords(page))
    stub.releaseStatus()
    report("the answer that was held back then shows Not connected", showsStatus(page, "Not connected"))


def checkFirstCheckFails(page, port, stub):
    """The first status check fails: the card says so and offers a way on, and asks once per press, not in a loop."""
    stub.answer = offAnswer
    stub.failStatus = True
    asked = len(stub.statusTimes)
    openTwitch(page, port)
    shown = showsStatus(page, "Couldn't check Twitch")
    page.wait_for_timeout(500)
    report("a failed first check shows Couldn't check Twitch with Check again, after one request", shown and page.locator("#twitchCheckBtn").is_enabled() and len(stub.statusTimes) == asked + 1, f"{statusWords(page)} requests={len(stub.statusTimes) - asked}")
    page.click("#twitchCheckBtn")
    page.wait_for_timeout(500)
    report("Check again that fails too leaves the button in place", showsStatus(page, "Couldn't check Twitch") and len(stub.statusTimes) == asked + 2, f"requests={len(stub.statusTimes) - asked}")
    stub.failStatus = False
    page.click("#twitchCheckBtn")
    report("Check again that works shows the real state", showsStatus(page, "Not connected") and connectButton(page).is_enabled(), statusWords(page))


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
    checkFirstCheckFails(page, port, stub)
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
