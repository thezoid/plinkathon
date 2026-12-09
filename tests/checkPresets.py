# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the Send results tab's output presets. Run it by hand:

    python tests/checkPresets.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: the empty output list, the select lists the server's presets in order, the note under it
for each preset (check sentence, help lines, docs link, hidden when there is nothing to say), what
Add output puts in the draft and the saved settings, the toast after adding (a click puts it away), and that preset text
never becomes markup or a non-https link.
This script never presses Send test and posts no event, and every output URL it saves points at a
closed local port, so nothing is ever sent to a real timer.
Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import json
import re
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
        links: Array.from(note.querySelectorAll(':scope > a')).map((a) => ({ text: a.textContent, href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel') })),
        helpLinks: Array.from(note.querySelectorAll('span a')).map((a) => ({ text: a.textContent, href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel') })),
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
    wantLocal = [{"text": url, "href": url, "target": "_blank", "rel": "noopener"} for url in re.findall(r"http://localhost:\d+/\S*", " ".join(preset["help"]))]
    report(f"{preset['label']}: a localhost address in a help line is a link and nothing else in a help line is", state["helpLinks"] == wantLocal and (preset["key"] != "mixItUp" or len(wantLocal) == 1), f"links={state['helpLinks']}")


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


def pointAtClosedPort(page, index, closedPort):
    fieldBox(page, index, "url").fill(f"http://127.0.0.1:{closedPort}/")


def saveAndCheck(page, port, count):
    page.click("#saveBtn")
    page.wait_for_function("() => document.getElementById('toast').textContent.includes('Settings saved')", timeout=10000)
    saved = call(port, "GET", "/api/settings")["outputs"]["targets"]
    isClean = len(saved) == count and all("check" not in t and "help" not in t for t in saved)
    report("the saved targets have no check or help keys", isClean, json.dumps([sorted(t) for t in saved]))


def checkEmptyList(page):
    text = page.inner_text("#panel-outputs .cardList .empty")
    report("with no outputs the list shows the presets-aware line", text == "No outputs yet. Pick your timer or bot below, then press Add output.", text)


def checkNoNote(page, presets):
    for preset in presets:
        choose(page, preset["key"])
        report(f"{preset['label']}: no note under the select", noteState(page)["hidden"])


def checkPresetScripts(page):
    """The note builder takes text only: markup stays text and a non-https source draws no link."""
    state = page.evaluate("""() => {
      const note = document.createElement('p');
      fillPresetNote(note, { key: 'x', label: 'X', help: ['<b>x</b>'], check: { product: 'P', version: 'v1', how: 'documentation only', checkedOn: '2026-01-02', sourceUrl: 'http://example.test/docs' } });
      return { bold: note.querySelectorAll('b').length, links: note.querySelectorAll('a').length, texts: Array.from(note.querySelectorAll('span')).map((n) => n.textContent) };
    }""")
    report("markup in a help line stays text and an http source draws no link", state["bold"] == 0 and state["links"] == 0 and state["texts"][1] == "<b>x</b>", f"state={state}")
    replayed = {"product": "P", "version": "v1", "how": "replayed on this PC", "checkedOn": "2026-01-02"}
    got = page.evaluate("(c) => presetCheckSentence(c)", replayed)
    state = page.evaluate("() => { const note = document.createElement('p'); fillPresetNote(note, undefined); return { hidden: note.hidden, kids: note.children.length, toast: presetAddedToast(undefined) }; }")
    report("with no preset the note stays hidden and empty and no toast is built", state == {"hidden": True, "kids": 0, "toast": ""}, f"state={state}")
    report("a replayed check reads as the replayed sentence", got == checkSentence(replayed) == "Replayed against P v1 on this PC on 2026-01-02.", got)


def addPreset(page, preset, closedPort):
    """Press Add output for a preset, point the new card at a closed port, return its index."""
    before = page.locator(cardTitles).count()
    choose(page, preset["key"])
    page.click(addButton)
    pointAtClosedPort(page, before, closedPort)
    return before


def checkToast(page, preset):
    """After Add output the toast repeats the check record and the select keeps its preset."""
    text = page.text_content("#toast")
    want = f"{preset['check']['product']} added, {shortCheck(preset['check'])}. Send test adds real time to your timer."
    report(f"{preset['label']}: the toast repeats the check record", text == want, f"toast={text}")
    kept = page.eval_on_selector(selectBox, "(s) => s.value")
    report(f"{preset['label']}: the select keeps the preset after Add output", kept == preset["key"], f"value={kept}")


def shoot(locator, path):
    locator.scroll_into_view_if_needed()
    locator.screenshot(path=str(path))
    return path


def takeNoteShots(page, byKey, shotsDir):
    saved = []
    wrap = page.locator("#panel-outputs .cardList").locator("xpath=..")
    for width in (1280, 560):
        page.set_viewport_size({"width": width, "height": 900})
        for key in ("mixItUp", "stagetimer"):
            choose(page, key)
            saved.append(shoot(wrap, shotsDir / f"{key}Note{width}.png"))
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
        checkEmptyList(page)
        checkSelect(page, presets)
        for key in ("subathonManager", "mixItUp", "stagetimer"):
            checkTimerNote(page, byKey[key])
        checkNoNote(page, [byKey[k] for k in ("webhook", "getUrl", "blank")])
        checkPresetScripts(page)
        shots = takeNoteShots(page, byKey, shotsDir)
        page.set_viewport_size({"width": 1280, "height": 900})
        index = checkAddCard(page, byKey["subathonManager"])
        pointAtClosedPort(page, index, closedPort)
        addPreset(page, byKey["mixItUp"], closedPort)
        checkToast(page, byKey["mixItUp"])
        page.set_viewport_size({"width": 560, "height": 900})
        addPreset(page, byKey["stagetimer"], closedPort)
        checkToast(page, byKey["stagetimer"])
        page.wait_for_selector("#toast.show")
        shots.append(shoot(page.locator("#toast"), shotsDir / "stagetimerToast560.png"))
        page.click("#toast")
        report("a click on the toast puts it away", not page.evaluate("document.getElementById('toast').classList.contains('show')"))
        toastBefore = page.text_content("#toast")
        addPreset(page, byKey["streamerbot"], closedPort)
        report("adding Streamer.bot changes no toast text", page.text_content("#toast") == toastBefore)
        saveAndCheck(page, port, 4)
        report("screenshots of the notes at 1280 and 560 px and the toast saved for the owner", all(p.exists() and p.stat().st_size > 0 for p in shots), "; ".join(p.name for p in shots))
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
