# SPDX-License-Identifier: AGPL-3.0-or-later
"""Copy and layout checks for checkResend.py: the skipped badge and Send test copy, how the dialog names one, two or many
outputs, and wrapping of long names and errors. Not a pytest file; checkResend.py calls it."""

from checkHarness import report
from checkResendKit import dialogState, openDialog, reloadAndSend, rowFor, setUp, shoot, target, waitUntil

skippedBadge = "Not sent: this result was 0 seconds and Skip results of 0 seconds is on."
skippedTest = "Skipped: the test result was 0 seconds and Skip results of 0 seconds is on. Set a base time above 0 to test."


def judgeSkipped(page, user, when):
    badge = rowFor(page, user).locator(".badge.skipped").evaluate("(n) => ({ text: n.textContent, cls: n.className, title: n.title })")
    buttons = rowFor(page, user).locator("button:has-text('Resend failed')").count()
    toast = page.text_content("#toast") or ""
    isRight = badge == {"text": "Zero timer skipped", "cls": "badge skipped", "title": skippedBadge} and buttons == 0 and "didn't accept" not in toast
    report(f"{when}: a 0 second result shows a neutral skipped badge with its reason, no Resend failed button and no failure toast", isRight, f"badge={badge} buttons={buttons} toast={toast}")


def checkSkipped(page, port, failingUrl):
    setUp(port, [target("Zero timer", failingUrl, skipZero=True)], zeroBalls=True)
    reloadAndSend(page, port, "zerouser", "#activity li:has-text('zerouser') .badge.skipped")
    page.wait_for_timeout(600)
    judgeSkipped(page, "zerouser", "live")
    page.reload()
    page.wait_for_selector("#activity li:has-text('zerouser') .badge.skipped")
    judgeSkipped(page, "zerouser", "after a reload")


def checkSkippedTest(page):
    page.click("#tab-outputs")
    card = page.locator("#panel-outputs .outputCard").first
    card.locator("button:has-text('Send test')").click()
    result = card.locator(".cardResult")
    waitUntil(page, lambda: result.text_content() not in ("Sending", "Not tested yet"))
    text, cls = result.text_content(), result.get_attribute("class")
    report("Send test on a skipped output says why in the neutral card look", text == skippedTest and cls == "cardResult", f"text={text} class={cls}")


def checkCopyHelpers(page):
    got = page.evaluate("""() => {
      const t = (...names) => names.map((name) => ({ name }));
      return [resendTitle(t('A')), resendTitle(t('A', 'B')), resendTitle(t('A', 'B', 'C')), joinNames(['A', 'B', 'C'])];
    }""")
    report("the dialog title names one, two or many outputs and joinNames reads A, B and C", got == ["Resend to A?", "Resend to A and B?", "Resend to 3 outputs?", "A, B and C"], f"got={got}")


def checkMixedRow(page, port, failingUrl, shotsDir):
    setUp(port, [target("Zero timer", failingUrl, skipZero=True), target("Plain timer", failingUrl)], zeroBalls=True)
    reloadAndSend(page, port, "mixeduser", "#activity li:has-text('mixeduser') .badge.failed")
    row = rowFor(page, "mixeduser")
    isRight = row.locator(".badge.skipped").count() == 1 and row.locator("button:has-text('Resend failed')").count() == 1
    report("one result can show a skipped badge and a failed badge with one Resend failed button", isRight)
    return shoot(page.locator("#activity"), shotsDir / "recentSkippedAndFailed1280.png")


def checkTwoOutputs(page, port, failingUrl):
    setUp(port, [target("Alpha timer", failingUrl, resendSafe=True), target("Beta timer", failingUrl)])
    reloadAndSend(page, port, "pairuser", "#activity li:has-text('pairuser') .badge.failed")
    waitUntil(page, lambda: rowFor(page, "pairuser").locator(".badge.failed").count() == 2, 15000)
    openDialog(page, "pairuser")
    state = dialogState(page)
    isRight = state["title"] == "Resend to Alpha timer and Beta timer?" and state["text"].startswith("Beta timer may already have added") and "Alpha timer" not in state["text"] and state["text"].count("last try") == 1
    report("two outputs are named with and, and only the one that is not Safe to resend is in the text and the last-try lines", isRight, f"state={state}")
    page.keyboard.press("Escape")


def checkLongText(page, port, longUrl, shotsDir):
    names = ["N" * 39 + "1", "N" * 39 + "2"]
    setUp(port, [target(name, longUrl) for name in names])
    reloadAndSend(page, port, "longuser", "#activity li:has-text('longuser') .badge.failed")
    waitUntil(page, lambda: rowFor(page, "longuser").locator(".badge.failed").count() == 2)
    openDialog(page, "longuser")
    shots = [shoot(page.locator("#confirmDialog"), shotsDir / "resendDialogLong1280.png")]
    page.set_viewport_size({"width": 560, "height": 900})
    sizes = page.evaluate("(() => { const d = document.getElementById('confirmDialog'); return [d.scrollWidth, d.clientWidth]; })()")
    shots.append(shoot(page.locator("#confirmDialog"), shotsDir / "resendDialogLong560.png"))
    report("40 character names and long errors wrap inside the dialog at 560 px", sizes[0] <= sizes[1], f"scrollWidth={sizes[0]} clientWidth={sizes[1]}")
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 1280, "height": 900})
    return shots
