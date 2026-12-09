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
Every output URL points at a closed local port or at this script's own long-error server, so nothing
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
from checkResendKit import LongError, dialogState, openDashboard, openDialog, resendButton, sendSub, setUp, target, waitUntil
warning = "Slow timer may already have added this time, even though the send looked like it failed. Resending could add it twice, so check your timer first."


def checkDialog(page):
    openDialog(page)
    state = dialogState(page)
    isRight = state["title"] == "Resend to Slow timer?" and state["text"].startswith(warning) and "Slow timer, last try: could not connect" in state["text"]
    report("Resend failed on an output that is not Safe to resend opens the warning with the output and its last error", isRight, f"state={state}")
    report("Don't resend has the focus and the buttons read Don't resend and Resend result", state["focus"] == "confirmCancel" and state["cancel"] == "Don't resend" and state["ok"] == "Resend result", f"state={state}")


def checkNothingSent(page, resends, count, label):
    page.wait_for_timeout(700)
    isClosed = page.evaluate("!document.getElementById('confirmDialog').open")
    report(label, isClosed and len(resends) == count, f"open={not isClosed} requests={len(resends)}")


def checkResendConfirmed(page, resends):
    page.click("#confirmOk")
    report("Resend result sends one request", waitUntil(page, lambda: len(resends) == 1) and len(resends) == 1, f"requests={len(resends)}")
    toast = page.text_content("#toast")
    report("Resend result shows the Resending toast", toast == "Resending to Slow timer", f"toast={toast}")
    page.wait_for_timeout(3500)  # the resend fails again once the closed port refuses it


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


def checkSafeResend(page, port, resends, closedUrl):
    setUp(port, [target("Slow timer", closedUrl, resendSafe=True)])
    page.reload()
    page.wait_for_selector(resendButton)
    page.click(resendButton)
    page.wait_for_timeout(500)
    isOpen = page.evaluate("document.getElementById('confirmDialog').open")
    report("with Safe to resend saved on, Resend failed asks nothing and sends one request", not isOpen and waitUntil(page, lambda: len(resends) == 2) and len(resends) == 2, f"open={isOpen} requests={len(resends)}")
    toast = page.text_content("#toast")
    report("the Safe to resend resend toast names the output", toast == "Resending to Slow timer", f"toast={toast}")
    page.wait_for_timeout(3000)  # let this resend fail against the closed port, so its failure toast cannot land in a later check


def checkRemoveDialog(page):
    page.click("#tab-outputs")
    page.click("#panel-outputs .outputCard button:has-text('Remove')")
    page.wait_for_selector("#confirmDialog[open]")
    label = page.text_content("#confirmCancel")
    report("the Remove dialog still says Cancel", label == "Cancel", f"label={label}")
    page.click("#confirmCancel")


def runChecks(port, shotsDir):
    """Start the long-error server (the only one this script listens on besides Plinkathon) and stop it in finally."""
    closedUrl = f"http://127.0.0.1:{freePort()}/"
    longServer = ThreadingHTTPServer(("127.0.0.1", 0), LongError)
    threading.Thread(target=longServer.serve_forever, daemon=True).start()
    try:
        runBrowser(port, shotsDir, closedUrl, f"http://127.0.0.1:{longServer.server_address[1]}/")
    finally:
        longServer.shutdown()
        longServer.server_close()


def runBrowser(port, shotsDir, closedUrl, longUrl):
    from playwright.sync_api import sync_playwright

    pageErrors, resends = [], []
    setUp(port, [target("Slow timer", closedUrl)])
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
        checkSafeResend(page, port, resends, closedUrl)
        checkRemoveDialog(page)
        checkSkipped(page, port, closedUrl)
        checkSkippedTest(page)
        checkCopyHelpers(page)
        shots = [checkMixedRow(page, port, closedUrl, shotsDir)]
        checkTwoOutputs(page, port, closedUrl)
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
