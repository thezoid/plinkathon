# SPDX-License-Identifier: AGPL-3.0-or-later
"""Takes the six pictures on the guide pages, from a scratch server with nothing private on the page. Run it by hand:

    python tests/checkGuideShots.py [--out <folder>]

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with Chromium installed in the
Python that runs it. Playwright is not a project dependency. The server runs under the
Python named by PLINKATHON_PYTHON when that is set, and otherwise under the checkout's .venv.

It starts its own server on a scratch data folder and a free port, posts four events with made-up names, and always stops
the server it started. Nothing reaches a real port: the output it saves points at a free port where nothing listens.

Pictures: dashboard-first-run, widget-links, settings-board, settings-outputs, settings-twitch and settings-obs, written
to docs/guide/images or to the folder given with --out. Right before each one, every text node, field value, placeholder
and title on the page is rewritten (the token becomes YOUR_TOKEN, this server's port becomes 8777, the scratch folder
becomes data), and the script fails when the token, the port, the scratch folder, the home folder or the user name is
still in the page. The user name is searched for inside any text, so an account called "user" fails on `{user}`.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, repoRoot, report, startServer, stopServer

imagesDir = repoRoot / "docs" / "guide" / "images"
minimumBytes = 10 * 1024
viewers = [
    {"type": "sub", "user": "ada_pixel"},
    {"type": "resub", "user": "mossy_fern", "tier": "2"},
    {"type": "gift", "user": "quill_fox", "count": 5},
    {"type": "sub", "user": "bright_owl", "tier": "prime"},
]
presetLabel = "Streamer.bot action"

# Both functions walk text nodes (hidden panels too), field values, placeholders, titles and aria labels.
maskScript = """(rules) => {
  const swap = (text) => rules.reduce((out, [from, to]) => out.split(from).join(to), text);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (['SCRIPT', 'STYLE'].includes(node.parentElement.tagName)) continue;
    const next = swap(node.nodeValue);
    if (next !== node.nodeValue) node.nodeValue = next;
  }
  for (const field of document.querySelectorAll('input, textarea')) {
    const next = swap(field.value);
    if (next !== field.value) field.value = next;
  }
  for (const node of document.querySelectorAll('[placeholder], [title], [aria-label]')) {
    for (const name of ['placeholder', 'title', 'aria-label']) {
      const value = node.getAttribute(name);
      if (value !== null && swap(value) !== value) node.setAttribute(name, swap(value));
    }
  }
}"""
leftScript = """(needles) => {
  const found = [];
  const look = (where, text) => needles.forEach((needle) => { if (text.toLowerCase().includes(needle.toLowerCase())) found.push(needle + ' in ' + where); });
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!['SCRIPT', 'STYLE'].includes(node.parentElement.tagName)) look('text', node.nodeValue);
  }
  document.querySelectorAll('input, textarea').forEach((field) => look('field ' + (field.id || field.name), field.value));
  document.querySelectorAll('[placeholder], [title], [aria-label]').forEach((node) => {
    ['placeholder', 'title', 'aria-label'].forEach((name) => look(name, node.getAttribute(name) || ''));
  });
  return found;
}"""


def withBothSlashes(path):
    text = str(path)
    return [text, text.replace("\\", "/"), text.replace("\\", "\\\\")]


def privateThings(token, port, dataDir):
    """The strings that must never be in a picture, as (text, label) pairs."""
    things = [(token, "the token"), (f":{port}", "this server's port")]
    things += [(form, "the scratch folder") for form in withBothSlashes(dataDir)]
    things += [(form, "the home folder") for form in withBothSlashes(Path.home())]
    things.append((Path.home().name, "the user name"))
    return things


def maskRules(token, port, dataDir, extra):
    rules = [(token, "YOUR_TOKEN")] + [(form, "data") for form in withBothSlashes(dataDir)] + extra
    return rules + [(f":{port}", ":8777")]


class Shooter:
    """Masks, checks and photographs one picture at a time, and reports one line per picture."""

    def __init__(self, page, port, dataDir, outDir, token):
        self.page, self.port, self.outDir = page, port, outDir
        self.extraRules = []
        self.things = privateThings(token, port, dataDir)
        self.token, self.dataDir = token, dataDir

    def mask(self):
        rules = maskRules(self.token, self.port, self.dataDir, self.extraRules)
        self.page.evaluate(maskScript, rules)

    def leftOver(self):
        """What is still on the page: only the private strings that mask would not already have replaced."""
        return self.page.evaluate(leftScript, [text for text, _ in self.things])

    def shoot(self, name, take):
        """take(path) writes the picture. The page is masked right before and checked right before and after."""
        path = self.outDir / f"{name}.png"
        self.mask()
        before = self.leftOver()
        take(path)
        after = self.leftOver()
        size = path.stat().st_size if path.exists() else 0
        report(f"{name}.png written", size > 0, "no file")
        report(f"{name}.png is larger than 10 KB ({size // 1024} KB)", size >= minimumBytes, f"{size} bytes")
        report(f"{name}.png has nothing private in the page", not before and not after, f"before={before} after={after}")
        return path


def landings(port):
    """Wait until every viewer's result exists, so the list and the stats are filled."""
    call(port, "POST", "/api/events", viewers)
    end = time.time() + 45
    while time.time() < end:
        if len(call(port, "GET", "/api/results")) >= len(viewers):
            return True
        time.sleep(0.5)
    return False


def peek(page, port):
    """Bring the widget up, so the preview shows a bright board, then give the entrance time to finish."""
    call(port, "POST", "/api/widget/peek?seconds=10")
    page.wait_for_timeout(2200)


def openTab(page, shooter, name):
    page.click(f"#tab-{name}")
    page.wait_for_selector(f"#panel-{name}:not([hidden])")
    shooter.mask()


def clipOf(page, firstSelector, lastSelector):
    """A full-page clip from the top of one element to the bottom of another."""
    box = page.evaluate(
        """([first, last]) => {
          const a = document.querySelector(first).getBoundingClientRect();
          const b = document.querySelector(last).getBoundingClientRect();
          const x = window.scrollX, y = window.scrollY;
          return { x: a.left + x, y: a.top + y, width: a.width, height: b.bottom - a.top };
        }""",
        [firstSelector, lastSelector],
    )
    return {key: round(value) for key, value in box.items()}


def takeElement(page, selector):
    def take(path):
        page.locator(selector).scroll_into_view_if_needed()
        page.locator(selector).screenshot(path=str(path))
    return take


def takeClip(page, firstSelector, lastSelector):
    def take(path):
        page.locator(firstSelector).scroll_into_view_if_needed()
        page.screenshot(path=str(path), full_page=True, clip=clipOf(page, firstSelector, lastSelector))
    return take


def addOutput(page, port, shooter):
    """The Streamer.bot action preset on Send results, saved pointing at a free port where nothing listens."""
    openTab(page, shooter, "outputs")
    page.select_option('select[aria-label="Output type"]', label=presetLabel)
    page.click("#panel-outputs button:has-text('Add output')")
    emptyPort = freePort()
    fields = page.eval_on_selector_all("#panel-outputs .outputCard input", "(nodes) => nodes.map((n) => [n.id, n.value])")
    urlId = next(fieldId for fieldId, value in fields if "7474" in value)
    page.fill(f"[id='{urlId}']", f"http://127.0.0.1:{emptyPort}/DoAction")
    before = call(port, "GET", "/api/results")
    page.evaluate("document.getElementById('toast').textContent = ''")
    page.click("#saveBtn")
    page.wait_for_function("document.getElementById('toast').textContent.includes('Settings saved')", timeout=10000)
    page.wait_for_function("document.getElementById('saveBar').hidden", timeout=10000)
    page.wait_for_timeout(6500)
    shooter.extraRules.append((f":{emptyPort}", ":7474"))
    shooter.things.append((f":{emptyPort}", "the stand-in port"))
    report("saving the output sent nothing: the results and their deliveries are as they were", call(port, "GET", "/api/results") == before, "the results changed")


def takeShots(page, port, dataDir, outDir, token):
    shooter = Shooter(page, port, dataDir, outDir, token)
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector("#activity li", timeout=15000)
    page.wait_for_selector("#linkList input")
    peek(page, port)
    shooter.shoot("dashboard-first-run", lambda path: page.screenshot(path=str(path)))
    shooter.shoot("widget-links", takeElement(page, ".previewPanel"))
    openTab(page, shooter, "twitch")
    shooter.shoot("settings-twitch", takeElement(page, "#panel-twitch"))
    openTab(page, shooter, "obs")
    shooter.shoot("settings-obs", takeElement(page, "#panel-obs"))
    openTab(page, shooter, "board")
    shooter.shoot("settings-board", takeClip(page, "#panel-board", "#evBox"))
    addOutput(page, port, shooter)
    shooter.shoot("settings-outputs", takeClip(page, "#panel-outputs .outputCard", "#panel-outputs .outputCard textarea[id$='-bodyTemplate']"))


def runChecks(port, dataDir, outDir):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    report("four viewers' balls landed", landings(port), "fewer than four results after 45 seconds")
    token = call(port, "GET", "/api/settings")["access"]["apiToken"]
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, locale="en-US")
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        takeShots(page, port, dataDir, outDir, token)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", help="folder for the pictures (default: docs/guide/images)")
    args = parser.parse_args()
    outDir = Path(args.out) if args.out else imagesDir
    outDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir()
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, dataDir, outDir)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"pictures: {outDir}")
    finish()


if __name__ == "__main__":
    sys.exit(main())
