# SPDX-License-Identifier: AGPL-3.0-or-later
"""Helpers shared by checkResend.py and checkResendCopy.py: settings, events, waiting, the dialog and the long-error server. Not a pytest file."""

import time
from http.server import BaseHTTPRequestHandler

from checkHarness import call

resendButton = "#activity button:has-text('Resend failed')"


class LongError(BaseHTTPRequestHandler):
    """Answers every request with a 500 and a 200 character plain text body."""

    def do_POST(self):
        body = b"x" * 200
        self.send_response(500)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class ShortError(LongError):
    """Answers every request with a 500 and a short plain text body: a failure the timer may have acted on."""

    def do_POST(self):
        body = b"down"
        self.send_response(500)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def target(name, url, **extra):
    return {"name": name, "url": url, "retries": 0, "timeoutMs": 5000, "sign": False, **extra}


def setUp(port, targets, zeroBalls=False):
    """Board off so results settle at once; with zeroBalls every slot pays 0x and nothing queues, so every result is 0 seconds."""
    slots = [{"label": "0x", "mode": "multiply", "value": 0, "weight": 1}] * 2
    board = {"enabled": True, "slots": slots, "maxQueuedBalls": 0} if zeroBalls else {"enabled": False}
    call(port, "PUT", "/api/settings", {"board": board, "events": {"secondsPerSub": 90}, "outputs": {"targets": targets}})


def sendSub(port, user):
    call(port, "POST", "/api/events", {"type": "sub", "user": user})


def waitUntil(page, test, ms=5000):
    """Poll with the page's own wait, so the browser keeps delivering its request events meanwhile."""
    end = time.time() + ms / 1000
    while time.time() < end:
        if test():
            return True
        page.wait_for_timeout(50)
    return False


def openDashboard(page, port, waitFor):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector(waitFor)


def rowFor(page, user):
    return page.locator("#activity li", has_text=user)


def openDialog(page, user=None):
    if user:
        rowFor(page, user).locator("button:has-text('Resend failed')").click()
    else:
        page.click(resendButton)
    page.wait_for_selector("#confirmDialog[open]")


def dialogState(page):
    return page.evaluate("""() => ({
      title: document.getElementById('confirmTitle').textContent,
      text: document.getElementById('confirmText').textContent,
      focus: document.activeElement.id,
      cancel: document.getElementById('confirmCancel').textContent,
      ok: document.getElementById('confirmOk').textContent,
    })""")


def reloadAndSend(page, port, user, waitFor):
    """Reload so the page holds the saved settings and a live socket, send one sub and wait for the selector."""
    page.reload()
    page.wait_for_function("() => ui.saved && ui.status")
    sendSub(port, user)
    page.wait_for_selector(waitFor, timeout=20000)


def shoot(locator, path):
    locator.scroll_into_view_if_needed()
    locator.screenshot(path=str(path))
    return path
