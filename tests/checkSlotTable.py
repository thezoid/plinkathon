# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the slot table's effects rows on the dashboard's Board tab. Run it by hand:

    python tests/checkSlotTable.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: "Show effects" opens a detail row under a slot, a landing sound, confetti choice and number
color set there are saved on the slot, Discard undoes them, Add slot and Mirror left half keep open
rows (and carry the effects) while Remove and Load a preset close them and give preset slots the
default effects, a file with no effect keys shows the defaults and never the text undefined, the
hint is shown, and a jackpot no slot reaches or a sub worth 0 seconds is said in words. Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, repoRoot, report, startServer, stopServer, writeWav

boardTab = "#tab-board"
landField = "slot-0-landSound"
confettiField = "#slot-0-confetti"
colorField = "#slot-0-floaterColor"
confettiNames = ["Auto (jackpots only)", "Always", "Never"]
hintText = "These apply when a ball lands in this slot, including balls already waiting. A landing sound set here also replaces the jackpot sound for this slot. Reduce motion turns all confetti off."
defaultEffects = {"landSound": "", "confetti": "auto", "floaterColor": ""}


def waitFor(page, expression, arg=None, timeout=8000):
    """True when the expression became truthy in the page, False when it did not in time."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=timeout)
        return True
    except Exception:
        return False


def toggleOf(page, number, verb):
    return page.locator(f'button[aria-label="{verb} effects for slot {number}"]')


def savedSlot(port, index):
    return call(port, "GET", "/api/settings")["board"]["slots"][index]


def saveAndWait(page):
    """Click Save and wait for its own toast: the last save's toast is blanked first so it cannot be mistaken for this one."""
    page.evaluate("document.getElementById('toast').textContent = ''")
    page.click("#saveBtn")
    return waitFor(page, "document.getElementById('toast').textContent.includes('Settings saved')")


def openRows(page, *numbers):
    """Open the effects rows of these slots (1-based) that are not open yet."""
    for number in numbers:
        show = toggleOf(page, number, "Show")
        if show.count():
            show.click()


def openRowIds(page):
    return page.eval_on_selector_all("tr.slotDetail", "(rows) => rows.map((row) => row.id)")


def effectsOf(slot):
    return {key: slot.get(key) for key in defaultEffects}


def openBoard(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector(boardTab)
    page.wait_for_selector(".slotTable")


def checkToggle(page):
    show = toggleOf(page, 1, "Show")
    before = show.get_attribute("aria-expanded")
    controls = show.get_attribute("aria-controls")
    show.click()
    isRowShown = page.locator("#slotDetail-0").is_visible()
    hide = toggleOf(page, 1, "Hide")
    after = hide.get_attribute("aria-expanded") if hide.count() else None
    label = hide.inner_text() if hide.count() else None
    report("Show effects opens the detail row and the button becomes Hide effects", before == "false" and controls == "slotDetail-0" and isRowShown and after == "true" and label == "Hide effects", f"before={before} controls={controls} shown={isRowShown} after={after} label={label}")


def checkLandSoundSaved(page, port):
    page.fill(f"#{landField}", "tick.wav")
    isFound = waitFor(page, "(id) => document.getElementById(id).closest('.soundControl').querySelector('.soundStatusText').textContent === 'Found in data/sounds'", landField, 4000)
    isBarShown = page.locator("#saveBar").is_visible()
    isSaved = saveAndWait(page)
    stored = savedSlot(port, 0)["landSound"]
    report("a landing sound typed in the detail row is found, marks the settings unsaved and is saved on the slot", isFound and isBarShown and isSaved and stored == "tick.wav", f"found={isFound} bar={isBarShown} saved={isSaved} stored={stored!r}")


def checkConfetti(page, port):
    openRows(page, 1)
    offered = page.eval_on_selector(confettiField, "(select) => [...select.options].map((option) => option.textContent)")
    page.select_option(confettiField, label="Never")
    isSaved = saveAndWait(page)
    stored = savedSlot(port, 0)["confetti"]
    report("the confetti select offers Auto (jackpots only), Always and Never, and Never is saved as off", offered == confettiNames and isSaved and stored == "off", f"offered={offered} saved={isSaved} stored={stored!r}")


def colorState(page):
    return page.evaluate(
        "([field]) => { const text = document.querySelector(field); const clear = text.closest('.field').querySelector('button'); return [text.value, text.placeholder, clear.disabled]; }",
        [colorField],
    )


def checkNumberColor(page, port):
    openRows(page, 1)
    empty = colorState(page)
    page.fill(colorField, "#00FF00")
    typed = colorState(page)
    page.click('#slotDetail-0 button:has-text("Use slot color")')
    cleared = colorState(page)
    page.fill(colorField, "#00FF00")
    isSaved = saveAndWait(page)
    stored = savedSlot(port, 0)["floaterColor"]
    isRight = empty == ["", "Slot color", True] and typed == ["#00FF00", "Slot color", False] and cleared == ["", "Slot color", True]
    report("the number color starts empty, Use slot color clears it, and a typed color is saved", isRight and isSaved and stored == "#00FF00", f"empty={empty} typed={typed} cleared={cleared} saved={isSaved} stored={stored!r}")


def draftSlots(page):
    return page.evaluate("ui.draft.board.slots")


def checkSlotTools(page, port):
    openRows(page, 1, 2)
    page.click('button:has-text("Add slot")')
    afterAdd = openRowIds(page)
    page.click('button:has-text("Mirror left half")')
    afterMirror = openRowIds(page)
    slots = draftSlots(page)
    isCopied = len(slots) == 10 and effectsOf(slots[-1]) == {"landSound": "tick.wav", "confetti": "off", "floaterColor": "#00FF00"}
    page.click('button[aria-label="Remove slot 10"]')
    afterRemove = openRowIds(page)
    openRows(page, 1, 2)
    page.select_option('select[aria-label="Load a slot preset"]', index=1)
    afterPreset = openRowIds(page)
    isSaved = saveAndWait(page)
    stored = call(port, "GET", "/api/settings")["board"]["slots"]
    isPlain = all(effectsOf(slot) == defaultEffects for slot in stored)
    isOpenKept = afterAdd == ["slotDetail-0", "slotDetail-1"] and afterMirror == ["slotDetail-0", "slotDetail-1"]
    report("Add slot and Mirror left half keep rows open and copy effects; Remove and a preset close them and preset slots start plain", isOpenKept and isCopied and afterRemove == [] and afterPreset == [] and isSaved and isPlain, f"add={afterAdd} mirror={afterMirror} copied={isCopied} remove={afterRemove} preset={afterPreset} saved={isSaved} plain={isPlain}")


def checkDiscard(page):
    openRows(page, 1)
    page.fill(f"#{landField}", "tick.wav")
    page.select_option(confettiField, label="Always")
    page.fill(colorField, "#112233")
    isDirty = page.locator("#saveBar").is_visible()
    page.click("#discardBtn")
    page.wait_for_selector(".slotTable")
    isBarGone = waitFor(page, "document.getElementById('saveBar').hidden")
    openRows(page, 1)
    shown = page.evaluate("([land, confetti, color]) => [document.getElementById(land).value, document.querySelector(confetti).value, document.querySelector(color).value]", [landField, confettiField, colorField])
    report("Discard puts the saved effects back", isDirty and isBarGone and shown == ["", "auto", ""], f"dirty={isDirty} barGone={isBarGone} shown={shown}")


def checkImportedDefaults(page, folder):
    board = json.loads((repoRoot / "tests" / "fixtures" / "settings-0.2.0.json").read_text(encoding="utf-8"))["board"]
    isOldFile = all("landSound" not in slot for slot in board["slots"])
    path = folder / "boardOnly.json"
    path.write_text(json.dumps({"board": board}), encoding="utf-8")
    page.set_input_files("#importFile", str(path))
    isImported = waitFor(page, "document.getElementById('toast').textContent.includes('Imported 1 section')")
    openRows(page, 1)
    shown = page.evaluate(
        "([land, confetti, color]) => [document.getElementById(land).value, document.querySelector(confetti).selectedOptions[0].textContent, document.querySelector(color).value]",
        [landField, confettiField, colorField],
    )
    values = page.eval_on_selector_all("#slotDetail-0 input, #slotDetail-0 select", "(inputs) => inputs.map((input) => input.value)")
    text = page.inner_text("#slotDetail-0")
    isClean = "undefined" not in text and all("undefined" not in value for value in values)
    report("a file with no effect keys shows empty sound, Auto (jackpots only) and an empty color, never undefined", isOldFile and isImported and shown == ["", confettiNames[0], ""] and isClean, f"oldFile={isOldFile} imported={isImported} shown={shown} values={values}")


def checkHint(page):
    openRows(page, 1)
    hint = page.inner_text("#slotDetail-0 .hint")
    report("the detail row shows the hint", hint == hintText, f"hint: {hint!r}")


def checkWorth(page, port):
    """What the page says about odds and events that can never pay out."""
    before = call(port, "GET", "/api/settings")
    call(port, "PUT", "/api/settings", {"board": {"jackpotAt": 100}})
    openBoard(page, port)
    text = page.inner_text("#evBox")
    report("with no slot at the jackpot, the odds line says so", text.endswith("No slot reaches the jackpot.") and "never" not in text, text)
    call(port, "PUT", "/api/settings", {"events": {"secondsPerSub": 0}})
    openBoard(page, port)
    text = page.inner_text("#evBox")
    report("a base time of 0 is named under the slots", text == "A tier 1 sub is worth 0 seconds, so it drops nothing. Check the base time and the multipliers on the Subs and gifts tab.", text)
    page.click("[data-test='{\"type\":\"sub\"}']")
    said = waitFor(page, "document.getElementById('testResult').textContent.startsWith('Worth 0 seconds, so nothing drops.')")
    report("a test sub worth 0 seconds is not called queued", said, page.inner_text("#testResult"))
    call(port, "PUT", "/api/settings", {"board": {"jackpotAt": before["board"]["jackpotAt"]}, "events": {"secondsPerSub": before["events"]["secondsPerSub"]}})


def takeShots(page, shotsDir):
    page.click("#discardBtn")
    page.wait_for_selector(".slotTable")
    openRows(page, 1, 2)
    page.fill(f"#{landField}", "tick.wav")
    saved = []
    for width in (1280, 560):
        page.set_viewport_size({"width": width, "height": 900})
        page.locator("#slotDetail-0").scroll_into_view_if_needed()
        path = shotsDir / f"boardSlots{width}.png"
        page.screenshot(path=str(path), full_page=True)
        saved.append(path)
    report("screenshots of the Board tab with two effects rows open at 1280 and 560 px saved for the owner", all(path.exists() and path.stat().st_size > 0 for path in saved), "; ".join(str(path) for path in saved))


def runChecks(port, folder, shotsDir):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openBoard(page, port)
        checkToggle(page)
        checkLandSoundSaved(page, port)
        checkConfetti(page, port)
        checkNumberColor(page, port)
        checkSlotTools(page, port)
        checkDiscard(page)
        checkImportedDefaults(page, folder)
        checkHint(page)
        takeShots(page, shotsDir)
        checkWorth(page, port)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonSlotShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        soundsDir = dataDir / "sounds"
        soundsDir.mkdir(parents=True)
        writeWav(soundsDir / "tick.wav", 0.1)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, Path(folder), shotsDir)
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
