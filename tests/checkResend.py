# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the resend warning and skipped results on the dashboard. Run it by hand:

    python tests/checkResend.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: Resend failed on an output that is not Safe to resend asks first (title, text, focus,
labels), Don't resend and Escape send nothing even after an earlier confirmed dialog, the warning
follows the saved settings and not unsaved edits, and an output marked Safe to resend resends at once.
A 0 second result shows a neutral skipped badge (never a Resend failed button or a failure toast) and a
skipped Send test says why. The dialog names one, two or many outputs, only the unsafe ones in its text,
and wraps 40 character names and long errors at 560 px.
Every failure of an output that is not Safe to resend asks first, a 500 and a refused connection alike.
Every output URL points at a closed local port or at this script's own error servers, so nothing
is ever sent to a real timer.
Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from checkHarness import finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkResendCopy import checkCopyHelpers, checkLongText, checkMixedRow, checkSkipped, checkSkippedTest, checkTwoOutputs
from checkResendKit import LongError, ShortError, dialogState, openDashboard, openDialog, reloadAndSend, resendButton, rowFor, sendSub, setUp, target, waitUntil
warning = "Slow timer may already have added this time, even though the send looked like it failed. Resending could add it twice, so check your timer first."


def checkDialog(page):
    openDialog(page)
    state = dialogState(page)
    isRight = state["title"] == "Resend to Slow timer?" and state["text"].startswith(warning) and "Slow timer, last try: HTTP 500: down" in state["text"]
    report("Resend failed on an output that is not Safe to resend opens the warning with the output and its last error", isRight, f"state={state}")
    report("Don't resend has the focus and the buttons read Don't resend and Resend result", state["focus"] == "confirmCancel" and state["cancel"] == "Don't resend" and state["ok"] == "Resend result", f"state={state}")


def checkNothingSent(page, resends, count, label):
    page.wait_for_timeout(700)
    isClosed = page.evaluate("!document.getElementById('confirmDialog').open")
    report(label, isClosed and len(resends) == count, f"open={not isClosed} requests={len(resends)}")


def recordToasts(page):
    """The 500 server answers in milliseconds and its failure toast replaces the Resending one, so record every toast text."""
    page.evaluate("""() => {
      window.toastTexts = [];
      new MutationObserver(() => window.toastTexts.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'), { childList: true, characterData: true, subtree: true });
    }""")


def checkResendConfirmed(page, resends):
    recordToasts(page)
    page.click("#confirmOk")
    report("Resend result sends one request", waitUntil(page, lambda: len(resends) == 1) and len(resends) == 1, f"requests={len(resends)}")
    toasts = page.evaluate("window.toastTexts")
    report("Resend result shows the Resending toast", "Resending to Slow timer" in toasts, f"toasts={toasts}")
    page.wait_for_timeout(3500)  # the resend fails again once the server answers 500 again


def checkEscapeAfterConfirm(page, resends):
    openDialog(page)
    page.keyboard.press("Escape")
    checkNothingSent(page, resends, 1, "Escape on a later dialog sends nothing, even after an earlier one was confirmed")


def checkStaleReturnValue(page):
    """Chromium 103 (OBS 30) keeps the last returnValue when Escape closes a dialog; close() without a value does the same here."""
    answer = page.evaluate("""async () => {
      const dialog = document.getElementById('confirmDialog');
      dialog.returnValue = 'ok';
      const asked = confirmAction('Stale', 'Stale value check');
      dialog.close();
      return await asked;
    }""")
    report("a dialog closed with no choice never counts as confirmed, even when the last one was", answer is False, f"answer={answer}")


def checkUnsavedEdit(page, resends):
    page.click("#tab-outputs")
    page.locator('[id="f-outputs.targets-0-resendSafe"]').click(force=True)
    openDialog(page)
    report("a Safe to resend switch that is not saved yet still gives the warning", dialogState(page)["title"] == "Resend to Slow timer?")
    page.keyboard.press("Escape")
    checkNothingSent(page, resends, 1, "Escape closes the unsaved-edit warning with nothing sent")


def checkSafeResend(page, port, resends, failingUrl):
    setUp(port, [target("Slow timer", failingUrl, resendSafe=True)])
    page.reload()
    page.wait_for_selector(resendButton)
    recordToasts(page)
    page.click(resendButton)
    page.wait_for_timeout(500)
    isOpen = page.evaluate("document.getElementById('confirmDialog').open")
    report("with Safe to resend saved on, Resend failed asks nothing and sends one request", not isOpen and waitUntil(page, lambda: len(resends) == 2) and len(resends) == 2, f"open={isOpen} requests={len(resends)}")
    toasts = page.evaluate("window.toastTexts")
    report("the Safe to resend resend toast names the output", "Resending to Slow timer" in toasts, f"toasts={toasts}")
    page.wait_for_timeout(3000)  # let this resend fail against the 500 server, so its failure toast cannot land in a later check


def checkRemoveDialog(page):
    page.click("#tab-outputs")
    page.click("#panel-outputs .outputCard button:has-text('Remove')")
    page.wait_for_selector("#confirmDialog[open]")
    label = page.text_content("#confirmCancel")
    report("the Remove dialog still says Cancel", label == "Cancel", f"label={label}")
    page.click("#confirmCancel")


def checkRefusedConnection(page, port, resends, refusedUrl):
    """A refused connection asks too: the warning covers every failure of an output that is not Safe to resend."""
    setUp(port, [target("Refused timer", refusedUrl)])
    reloadAndSend(page, port, "refuseduser", "#activity li:has-text('refuseduser') .badge.failed")
    before = len(resends)
    rowFor(page, "refuseduser").locator("button:has-text('Resend failed')").click()
    page.wait_for_selector("#confirmDialog[open]")
    state = dialogState(page)
    report("a refused connection on an output that is not Safe to resend opens the warning, as the spec says for every reason", state["title"] == "Resend to Refused timer?" and "Refused timer, last try:" in state["text"], f"state={state}")
    page.click("#confirmCancel")
    checkNothingSent(page, resends, before, "Don't resend on the refused-connection warning sends nothing")
    rowFor(page, "refuseduser").locator("button:has-text('Resend failed')").click()
    page.wait_for_selector("#confirmDialog[open]")
    page.click("#confirmOk")
    report("Resend result on the refused-connection warning sends one request", waitUntil(page, lambda: len(resends) == before + 1), f"requests={len(resends)}")
    page.wait_for_timeout(1000)


def runChecks(port, shotsDir):
    """Start the two error servers (the only ones this script listens on besides Plinkathon) and stop them in finally."""
    refusedUrl = f"http://127.0.0.1:{freePort()}/"
    servers = [ThreadingHTTPServer(("127.0.0.1", 0), handler) for handler in (LongError, ShortError)]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    longUrl, failingUrl = (f"http://127.0.0.1:{server.server_address[1]}/" for server in servers)
    try:
        runBrowser(port, shotsDir, refusedUrl, failingUrl, longUrl)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def runBrowser(port, shotsDir, refusedUrl, failingUrl, longUrl):
    from playwright.sync_api import sync_playwright

    pageErrors, resends = [], []
    setUp(port, [target("Slow timer", failingUrl)])
    sendSub(port, "viewer1")
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.on("request", lambda request: resends.append(request.url) if request.url.endswith("/resend") else None)
        openDashboard(page, port, resendButton)
        checkDialog(page)
        page.click("#confirmCancel")
        checkNothingSent(page, resends, 0, "Don't resend sends nothing")
        openDialog(page)
        checkResendConfirmed(page, resends)
        page.wait_for_selector(resendButton)
        checkEscapeAfterConfirm(page, resends)
        checkStaleReturnValue(page)
        checkUnsavedEdit(page, resends)
        checkSafeResend(page, port, resends, failingUrl)
        checkRemoveDialog(page)
        checkSkipped(page, port, failingUrl)
        checkSkippedTest(page)
        checkCopyHelpers(page)
        shots = [checkMixedRow(page, port, failingUrl, shotsDir)]
        checkTwoOutputs(page, port, failingUrl)
        checkRefusedConnection(page, port, resends, refusedUrl)
        shots += checkLongText(page, port, longUrl, shotsDir)
        report("screenshots of the long-text dialog and the skipped and failed badges saved for the owner", all(p.exists() and p.stat().st_size > 0 for p in shots), "; ".join(p.name for p in shots))
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonResendShots"))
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
