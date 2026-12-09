# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the Send results tab's output presets. Run it by hand:

    python tests/checkPresets.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: the select lists the server's presets in order, the note under it for each timer preset
(check sentence, help lines, docs link), what Add output puts in the draft and the saved settings.
This script never presses Send test and posts no event, and every output URL it saves points at a
closed local port, so nothing is ever sent to a real timer.
Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer

selectBox = "#panel-outputs select[aria-label='Output type']"
noteBox = "#panel-outputs .presetNote"
addButton = "#panel-outputs button:has-text('Add output')"
cardTitles = "#panel-outputs .outputCard h3"


def presetsFromSchema(port):
    """The presets exactly as the server hands them to the dashboard."""
    defs = call(port, "GET", "/api/settings/schema")["$defs"]
    return next(d["properties"]["targets"]["presets"] for d in defs.values() if "targets" in d.get("properties", {}))


def checkSentence(check):
    """The check sentence in the 05-UI-SPEC wording, rebuilt here so the page's own copy is tested against it."""
    product, version, checkedOn = check["product"], check["version"], check["checkedOn"]
    if check["how"] == "replayed on this PC":
        return f"Replayed against {product} {version} on this PC on {checkedOn}."
    if check["how"] == "documentation only":
        return f"Checked against the {product} documentation on {checkedOn} ({version}). Not replayed on this PC."
    return f"Checked against the {product} {version} documentation and source code on {checkedOn}. Not replayed on this PC."


def shortCheck(check):
    if check["how"] == "replayed on this PC":
        return f"replayed on this PC on {check['checkedOn']}"
    if check["how"] == "documentation only":
        return f"checked against its documentation on {check['checkedOn']}"
    return f"checked against its documentation and source on {check['checkedOn']}"


def fieldBox(page, index, key):
    return page.locator(f'[id="f-outputs.targets-{index}-{key}"]')


def openOutputs(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector("#tab-outputs")
    page.click("#tab-outputs")
    page.wait_for_selector(selectBox)


def noteState(page):
    return page.evaluate("""(sel) => {
      const note = document.querySelector(sel);
      return {
        hidden: note.hidden,
        lines: Array.from(note.querySelectorAll('span')).map((n) => n.textContent),
        links: Array.from(note.querySelectorAll('a')).map((a) => ({ text: a.textContent, href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel') })),
        live: note.getAttribute('aria-live'),
      };
    }""", noteBox)


def choose(page, key):
    page.select_option(selectBox, key)


def checkSelect(page, presets):
    labels = page.locator(f"{selectBox} option").all_inner_texts()
    report("the select lists the schema's presets in order with their labels", labels == [p["label"] for p in presets], f"labels={labels}")
    report("the dashboard keeps no preset list of its own", page.evaluate("typeof outputPresets") == "undefined")
    first = page.eval_on_selector(selectBox, "(s) => s.options[s.selectedIndex].text")
    report("on load the select shows Streamer.bot action and the note is hidden", first == "Streamer.bot action" and noteState(page)["hidden"], f"first={first}")


def checkTimerNote(page, preset):
    choose(page, preset["key"])
    state = noteState(page)
    check = preset["check"]
    want = [checkSentence(check), *preset["help"]]
    link = state["links"]
    linkIsRight = link == [{"text": f"Open the {check['product']} docs", "href": check["sourceUrl"], "target": "_blank", "rel": "noopener"}]
    report(f"{preset['label']}: the note shows the check sentence, both help lines and the docs link", not state["hidden"] and state["lines"] == want and linkIsRight and state["live"] == "polite", f"state={state}")


def checkAddCard(page, preset):
    """Add output with a timer preset adds a filled card; the draft and the saved settings hold no check info."""
    target = preset["target"]
    before = page.locator(cardTitles).count()
    choose(page, preset["key"])
    page.click(addButton)
    titles = page.locator(cardTitles).all_inner_texts()
    index = before
    report(f"{preset['label']}: Add output adds a card titled {target['name']}", titles == [*titles[:index], target["name"]] and len(titles) == before + 1, f"titles={titles}")
    isFilled = fieldBox(page, index, "url").input_value() == target["url"] and fieldBox(page, index, "bodyTemplate").input_value() == target.get("bodyTemplate", "")
    report(f"{preset['label']}: the card holds the preset's URL and body", isFilled)
    switches = fieldBox(page, index, "skipZero").is_checked(), fieldBox(page, index, "resendSafe").is_checked()
    report(f"{preset['label']}: Skip results of 0 seconds is on and Safe to resend is off", switches == (True, False), f"switches={switches}")
    draft = page.evaluate("JSON.stringify(ui.draft.outputs.targets)")
    keys = {key for item in json.loads(draft) for key in item}
    report(f"{preset['label']}: the draft holds neither check info nor help", "checkedOn" not in draft and "sourceUrl" not in draft and not keys & {"check", "help"}, draft[:200])
    return index


def saveWithClosedPort(page, port, index, closedPort):
    fieldBox(page, index, "url").fill(f"http://127.0.0.1:{closedPort}/")
    page.click("#saveBtn")
    page.wait_for_function("() => document.getElementById('toast').textContent.includes('Settings saved')", timeout=10000)
    saved = call(port, "GET", "/api/settings")["outputs"]["targets"]
    report("the saved target has no check or help keys", "check" not in saved[index] and "help" not in saved[index], json.dumps(sorted(saved[index])))
    return saved


def runChecks(port, shotsDir):
    from playwright.sync_api import sync_playwright

    presets = presetsFromSchema(port)
    byKey = {p["key"]: p for p in presets}
    closedPort = freePort()
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openOutputs(page, port)
        checkSelect(page, presets)
        checkTimerNote(page, byKey["subathonManager"])
        index = checkAddCard(page, byKey["subathonManager"])
        saveWithClosedPort(page, port, index, closedPort)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonPresetShots"))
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
