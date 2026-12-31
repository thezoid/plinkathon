# SPDX-License-Identifier: AGPL-3.0-or-later
"""The state checks for the Twitch card past the login flow: connected, needs login, can't reach Twitch, the
top bar pill, the Disconnect dialog, the gap note and the button row rules. Not a pytest file."""

from checkHarness import report
from checkTwitchStub import (
    becomes, connectButton, connectedAnswer, errorAnswer, load, needsLoginAnswer, notSetUpAnswer, offAnswer, showsStatus, startLogin,
    statusWords,
)

stateCopy = {
    "connected": ("Connected", "ok", "Subs, resubs and gifts on your channel now drop balls."),
    "needsLogin": ("Needs login", "problem", "Twitch no longer accepts the saved login, so new subs are not reaching the board. This also happens after you change the Client ID. Connect again to carry on."),
    "error": ("Can't reach Twitch", "problem", "Plinkathon can't reach Twitch right now and keeps trying by itself. If this lasts, check your internet connection, or press Disconnect Twitch and connect again."),
}
pillTable = [
    ("off", "Twitch off", ""), ("connecting", "Connecting to Twitch", ""), ("connected", "Twitch connected", "good"),
    ("needsLogin", "Twitch needs login", "bad"), ("error", "Twitch not reachable", "bad"), (None, "Twitch off", ""),
]
disconnectText = "Subs, resubs and gifts will stop dropping balls until you connect again. Plinkathon deletes the Twitch login it saved on this PC."
disconnectedToast = "Twitch disconnected. The saved login is deleted from this PC."
failedToast = "Couldn't disconnect Twitch. Press Disconnect Twitch again, or delete tokens.json in the data folder."
gapStart = "2026-12-10T01:02:00+00:00"
gapEnd = "2026-12-10T01:04:00+00:00"


def dotClass(page):
    return page.get_attribute("#twitchCard .twitchStatus .statusDot", "class")


def checkPopulated(page, port, stub):
    for word, (words, dot, body) in stateCopy.items():
        load(page, port, stub, {"status": word, "configured": True})
        isBodyRight = page.inner_text("#twitchBody") == body
        report(f"{word}: the status line, the {dot} dot and the body match the copy", statusWords(page) == words and dot in dotClass(page) and isBodyRight, f"{statusWords(page)} {dotClass(page)}")
    load(page, port, stub, connectedAnswer)
    ghost = "ghost" in page.get_attribute("#twitchDisconnectBtn", "class") and page.inner_text("#twitchDisconnectBtn") == "Disconnect Twitch"
    report("connected: a ghost Disconnect Twitch button and the two notes", ghost and page.locator("#twitchCard .twitchNotes p").count() == 2)
    load(page, port, stub, needsLoginAnswer)
    report("needs login: Connect Twitch is the primary action", connectButton(page).inner_text() == "Connect Twitch" and "primary" in connectButton(page).get_attribute("class"))
    load(page, port, stub, errorAnswer)
    report("can't reach Twitch: Disconnect Twitch is a ghost button", "ghost" in page.get_attribute("#twitchDisconnectBtn", "class"))


def checkPill(page, port, stub):
    load(page, port, stub, offAnswer)
    becomes(page, "() => ui.status !== null")
    for word, text, state in pillTable:
        page.evaluate("(w) => { const s = { ...ui.status }; if (w === null) delete s.twitch; else s.twitch = w; setStatus(s); }", word)
        seen = page.evaluate("() => { const p = document.getElementById('twitchPill'); return { text: p.querySelector('.pillText').textContent, good: p.classList.contains('good'), bad: p.classList.contains('bad'), title: p.title }; }")
        isRight = seen["text"] == text and seen["good"] == (state == "good") and seen["bad"] == (state == "bad") and seen["title"] == (word or "off")
        report(f"the pill for {word} reads {text} ({state or 'neutral'})", isRight, str(seen))
    load(page, port, stub, needsLoginAnswer)
    report("a lost login shows on every tab: the pill is in the top bar outside the Twitch panel", page.evaluate("() => !document.getElementById('panel-twitch').contains(document.getElementById('twitchPill'))"))


def dialogState(page):
    return page.evaluate("() => { const d = document.getElementById('confirmDialog'); return { open: d.open, twitch: d.classList.contains('twitchDialog'), title: document.getElementById('confirmTitle').textContent, text: document.getElementById('confirmText').textContent, ok: document.getElementById('confirmOk').textContent, cancel: document.getElementById('confirmCancel').textContent, focus: document.activeElement.id }; }")


def checkDisconnect(page, port, stub):
    load(page, port, stub, connectedAnswer)
    page.click("#twitchDisconnectBtn")
    seen = dialogState(page)
    want = {"open": True, "twitch": True, "title": "Disconnect Twitch?", "text": disconnectText, "ok": "Disconnect Twitch", "cancel": "Keep connected", "focus": "confirmCancel"}
    report("Disconnect while connected asks first, with Keep connected focused", seen == want, str(seen))
    page.click("#confirmCancel")
    page.wait_for_timeout(200)
    report("Keep connected posts nothing and removes the dialog class", stub.posts == [] and not dialogState(page)["twitch"] and statusWords(page) == "Connected", f"posts={stub.posts}")
    page.click("#twitchDisconnectBtn")
    page.click("#confirmOk")
    shown = becomes(page, "(t) => document.getElementById('toast').textContent === t", disconnectedToast)
    report("confirming posts to disconnect, shows the toast and Not connected, and clears the class", shown and showsStatus(page, "Not connected") and stub.posts == ["disconnect"] and not dialogState(page)["twitch"], f"posts={stub.posts}")
    load(page, port, stub, errorAnswer)
    page.click("#twitchDisconnectBtn")
    report("Disconnect in the can't reach state acts at once with no dialog", showsStatus(page, "Not connected") and stub.posts == ["disconnect"] and not dialogState(page)["open"])
    load(page, port, stub, connectedAnswer)
    stub.disconnectCode = 500
    page.click("#twitchDisconnectBtn")
    page.click("#confirmOk")
    shown = becomes(page, "(t) => document.getElementById('toast').textContent === t", failedToast)
    report("a failed disconnect shows the error toast and keeps the card", shown and statusWords(page) == "Connected" and page.locator("#twitchDisconnectBtn").is_enabled())


def gapText(page, iso):
    return page.evaluate("(iso) => new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })", iso)


def checkGap(page, port, stub):
    load(page, port, stub, {**connectedAnswer, "gap": {"start": gapStart, "end": gapEnd}})
    want = f"Twitch dropped from {gapText(page, gapStart)} to {gapText(page, gapEnd)}. Subs in that time may be missing, because Twitch doesn't send them again. Check your Twitch activity feed and add any that are missing with Try it."
    note = page.locator(".twitchGap")
    report("a gap shows its note with both times and a Hide gap note button", note.count() == 1 and note.locator("p").inner_text() == want and page.inner_text("#twitchHideGapBtn") == "Hide gap note", note.inner_text() if note.count() else "none")
    pillBad = page.evaluate("document.getElementById('twitchPill').classList.contains('bad')")
    report("the gap note leaves the status line and the pill alone", statusWords(page) == "Connected" and "problem" not in dotClass(page) and not pillBad)
    page.click("#twitchHideGapBtn")
    report("Hide gap note hides it", page.locator(".twitchGap").count() == 0)
    page.evaluate("twitchRefresh()")
    report("the same gap stays hidden after the next status answer", page.locator(".twitchGap").count() == 0)
    stub.answer = {**connectedAnswer, "gap": {"start": gapStart, "end": "2026-12-10T02:30:00+00:00"}}
    page.evaluate("twitchRefresh()")
    report("a gap with a new end shows again", becomes(page, "() => document.querySelectorAll('.twitchGap').length === 1", None, 3000))


def checkRowAndPrimary(page, port, stub):
    counts = {}
    for name, answer in (("off", offAnswer), ("notSetUp", notSetUpAnswer), ("needsLogin", needsLoginAnswer), ("connected", connectedAnswer), ("error", errorAnswer)):
        load(page, port, stub, answer)
        counts[name] = (page.locator("#twitchCard .buttonRow button").count(), page.locator("#panel-twitch button.primary:visible").count())
    load(page, port, stub, offAnswer)
    startLogin(page, stub)
    counts["waiting"] = (page.locator("#twitchCard .buttonRow button").count(), page.locator("#panel-twitch button.primary:visible").count())
    report("the button row never holds more than two buttons", all(rows <= 2 for rows, _ in counts.values()), str(counts))
    report("Connect Twitch is the only accent button on the tab in the off and needs login states", counts["off"][1] == 1 and counts["needsLogin"][1] == 1, str(counts))
