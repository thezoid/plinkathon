# SPDX-License-Identifier: AGPL-3.0-or-later
"""Layout checks and screenshots for the Twitch tab at 1280 and 560 px: long code, address, gap note, notes and
switch titles stay inside the card, and the tab's dirty dot follows the Client ID field. Not a pytest file."""

from checkHarness import report
from checkTwitchStub import (
    clientId, connectedAnswer, load, needsLoginAnswer, notSetUpAnswer, offAnswer, startLogin,
)

widths = (1280, 560)
gap = {"start": "2026-12-10T01:02:00+00:00", "end": "2026-12-10T01:04:00+00:00"}
boxes = """(selectors) => {
  const card = document.getElementById('twitchCard').getBoundingClientRect();
  const out = { card: card.right, inside: {} };
  for (const sel of selectors) {
    const node = document.querySelector(sel);
    out.inside[sel] = node ? node.getBoundingClientRect().right <= card.right + 0.5 : null;
  }
  out.cardScrolls = document.getElementById('twitchCard').scrollWidth > document.getElementById('twitchCard').clientWidth + 1;
  return out;
}"""


def shoot(locator, path, saved):
    locator.scroll_into_view_if_needed()
    locator.screenshot(path=str(path))
    saved.append(path)


def insideCard(page, selectors):
    seen = page.evaluate(boxes, selectors)
    return not seen["cardScrolls"] and all(seen["inside"][sel] is not False for sel in selectors) and all(v is not None for v in seen["inside"].values()), seen


def checkSwitches(page, width):
    seen = page.evaluate("""() => Array.from(document.querySelectorAll('#panel-twitch .switchField')).map((f) => ({ label: f.querySelector('label').getBoundingClientRect().right <= f.getBoundingClientRect().right + 0.5, hint: f.querySelector('.hint').getBoundingClientRect().right <= f.getBoundingClientRect().right + 0.5, wide: f.getBoundingClientRect().width }))""")
    report(f"at {width} px both switch titles and descriptions wrap inside their cells", len(seen) == 2 and all(s["label"] and s["hint"] for s in seen), str(seen))


def checkNotes(page, width):
    seen = page.evaluate("""() => { const n = document.querySelector('.twitchNotes'); return { max: getComputedStyle(n).maxWidth, fits: n.getBoundingClientRect().right <= document.getElementById('twitchCard').getBoundingClientRect().right + 0.5 }; }""")
    report(f"at {width} px the notes wrap inside the card at a 75ch measure", seen["max"] != "none" and seen["fits"], str(seen))


def shootWidth(page, port, stub, shotsDir, width, saved):
    page.set_viewport_size({"width": width, "height": 900})
    panel = page.locator("#panel-twitch")
    load(page, port, stub, notSetUpAnswer)
    shoot(panel, shotsDir / f"twitchNotSet{width}.png", saved)
    load(page, port, stub, offAnswer)
    checkSwitches(page, width)
    checkNotes(page, width)
    shoot(panel, shotsDir / f"twitchOff{width}.png", saved)
    startLogin(page, stub)
    ok, seen = insideCard(page, [".twitchCode", ".twitchCodeValue", "#twitchCodeBox code", "#twitchCodeBox a"])
    report(f"at {width} px the 40 character code and 300 character address stay inside the card", ok, str(seen))
    shoot(panel, shotsDir / f"twitchCode{width}.png", saved)
    load(page, port, stub, {**connectedAnswer, "gap": gap})
    ok, seen = insideCard(page, [".twitchGap", ".twitchGap p"])
    report(f"at {width} px the gap note stays inside the card", ok, str(seen))
    shoot(panel, shotsDir / f"twitchConnectedGap{width}.png", saved)
    load(page, port, stub, needsLoginAnswer)
    shoot(panel, shotsDir / f"twitchNeedsLogin{width}.png", saved)
    load(page, port, stub, connectedAnswer)
    page.click("#twitchDisconnectBtn")
    path = shotsDir / f"twitchDisconnectDialog{width}.png"
    page.screenshot(path=str(path))
    saved.append(path)
    page.click("#confirmCancel")


def checkShots(page, port, stub, shotsDir):
    saved = []
    for width in widths:
        shootWidth(page, port, stub, shotsDir, width, saved)
    page.set_viewport_size({"width": 1280, "height": 900})
    report("screenshots of every state at 1280 and 560 px saved for the owner", len(saved) == 12 and all(p.exists() and p.stat().st_size > 0 for p in saved), "; ".join(p.name for p in saved))


def checkDirtyDot(page, port, stub):
    load(page, port, stub, offAnswer)
    isClean = page.evaluate("!document.getElementById('tab-twitch').classList.contains('dirty')")
    page.fill("#f-twitch-clientId", "different")
    isDirty = page.evaluate("document.getElementById('tab-twitch').classList.contains('dirty')")
    page.click("#discardBtn")
    isBack = page.evaluate("!document.getElementById('tab-twitch').classList.contains('dirty')") and page.input_value("#f-twitch-clientId") == clientId
    report("editing the Client ID shows the tab's dirty dot and Discard removes it", isClean and isDirty and isBack, f"clean={isClean} dirty={isDirty} back={isBack}")
