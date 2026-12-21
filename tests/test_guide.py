# SPDX-License-Identifier: AGPL-3.0-or-later
"""Keeps the pages in docs/guide true.

Bold on a guide page is the exact name of something on a Plinkathon screen, and nothing else is bold.
Italics is a name in another product. Code is text to type. These tests collect the bold names and compare them with
the settings schema and the dashboard files, so renaming a button or a settings title fails here with the page and the
name. No server and no browser: the schema is read in process and the dashboard files are read as text.
"""

import re
from pathlib import Path

from plinkathon import sourceUrl
from plinkathon.config import Settings

repoDir = Path(__file__).resolve().parent.parent
guideDir = repoDir / "docs" / "guide"
staticDir = repoDir / "plinkathon" / "static"

boldMark = re.compile(r"\*\*([^*\n]+)\*\*")
fencedBlock = re.compile(r"^[ \t]*(`{3,}|~{3,}).*?^[ \t]*\1[ \t]*$", re.DOTALL | re.MULTILINE)
codeSpan = re.compile(r"`[^`\n]*`")
htmlComment = re.compile(r"<!--.*?-->", re.DOTALL)
quotedLiteral = re.compile(r'"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\\n]|\\.)*)`')
tagText = re.compile(r">([^<>]*)<")
wholeLineComment = re.compile(r"^[ \t]*//.*$", re.MULTILINE)
orderedStep = re.compile(r"^[ \t]*\d+\.[ \t]+\S")
heading = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t#]*$", re.MULTILINE)
linkTarget = re.compile(r"(!?)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
isoDate = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

# Settings titles that are also literal text in the dashboard files. Renaming one of these on one side alone would not
# fail the bold-name test, because the other side still holds the same words. This list is checked against both sides
# instead. When you rename one, change the guide pages and this list together.
titlesTheDashboardAlsoSpells = {
    "Big entrance", "Color", "Entrance", "Entrance keyframes", "Exit", "Exit keyframes", "Label",
    "Mode", "Prime sub", "Resub", "Settings", "Sub", "Value", "Weight",
}


# The numbered pages, in reading order. A page cannot be dropped or renamed without changing this list on purpose.
numberedPages = [
    "01-install.md", "02-first-run.md", "03-obs.md", "04-send-subs-in.md", "05-kick.md", "06-outputs.md",
    "07-customize.md", "08-obs-websocket.md", "09-backup-and-move.md", "10-upgrade.md", "11-troubleshooting.md",
]


def schemaNames():
    """Every title, dropdown label and preset label in the settings schema."""
    names = set()

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("title"), str):
                names.add(node["title"])
            labels = node.get("enumLabels")
            if isinstance(labels, dict):
                names.update(value for value in labels.values() if isinstance(value, str))
            presets = node.get("presets")
            if isinstance(presets, list):
                names.update(item["label"] for item in presets if isinstance(item, dict) and isinstance(item.get("label"), str))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(Settings.model_json_schema())
    return names


def staticNames():
    """Every whole string literal in the dashboard scripts (.js) and every whole tag text in its pages (.html).

    A name that lives on only in a whole-line comment is not known, and a half of a name is not either.
    """
    names = set()
    for path in sorted(staticDir.iterdir()):
        if path.suffix not in (".html", ".js"):
            continue
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            names.update(" ".join(found.split()) for found in tagText.findall(text))
            continue
        names.update(first or second for first, second in quotedLiteral.findall(wholeLineComment.sub("", text)))
    names.discard("")
    return names


def stripCode(text):
    """The page text without fenced blocks, code spans and HTML comments, which may hold anything."""
    return codeSpan.sub("", htmlComment.sub("", fencedBlock.sub("", text)))


def unknownMarks(text, known):
    """The bold names on a page that are not in known, in order."""
    marks = (" ".join(found.split()) for found in boldMark.findall(stripCode(text)))
    return [mark for mark in marks if mark not in known]


def guidePages():
    return sorted(guideDir.glob("*.md"))


def stepPages():
    """The numbered pages and the Twitch page: pages with steps, results and a closing 'What was checked'."""
    return [page for page in guidePages() if re.match(r"\d\d-", page.name) or page.name == "twitch.md"]


def slugOf(headingText):
    """The anchor GitHub gives a heading: lowercase, punctuation dropped, spaces to hyphens."""
    plain = re.sub(r"[*_`]|\[([^\]]*)\]\([^)]*\)", lambda found: found.group(1) or "", headingText).lower()
    return re.sub(r" ", "-", re.sub(r"[^\w\- ]", "", plain))


def anchorsIn(path):
    text = fencedBlock.sub("", path.read_text(encoding="utf-8"))
    return {slugOf(found.group(2)) for found in heading.finditer(text)}


def nextLineIsIndented(lines, index):
    """Whether the first line with text after lines[index] starts with a space or a tab."""
    for line in lines[index + 1:]:
        if line.strip():
            return line.startswith((" ", "\t"))
    return False


def stepsOf(text):
    """Each ordered step on a page as one string: its line plus the lines that belong to it."""
    lines = fencedBlock.sub("    ", text).splitlines()
    steps = []
    index = 0
    while index < len(lines):
        if not orderedStep.match(lines[index]):
            index += 1
            continue
        step = [lines[index]]
        index += 1
        while index < len(lines) and not orderedStep.match(lines[index]) and not lines[index].startswith("#"):
            if not lines[index].strip() and not nextLineIsIndented(lines, index):
                break
            step.append(lines[index])
            index += 1
        steps.append(" ".join(step))
    return steps


def testMarkCheckCatchesARenamedTitle():
    known = schemaNames() | staticNames()
    assert unknownMarks("**Subs and gifts** and **Subs & gifts**", known) == ["Subs & gifts"]
    assert unknownMarks("`**Not a name**` and <!-- **Hidden** --> and\n```\n**Fenced**\n```\n", known) == []
    assert unknownMarks("**Load a preset**, **Viewer name**, **Tier**, **Add output**", known) == []
    assert unknownMarks("**Add outp**", known) == ["Add outp"]
    holdTitle = Settings.model_json_schema()["$defs"]["AnimationSettings"]["properties"]["holdAfterMs"]["title"]
    without = schemaNames() - {holdTitle}
    assert unknownMarks(f"**{holdTitle}**", without | staticNames()) == [holdTitle]
    stale = sorted(titlesTheDashboardAlsoSpells - schemaNames())
    assert not stale, f"{stale} is no longer a settings title. Update the guide pages and titlesTheDashboardAlsoSpells together."
    offScreen = sorted(titlesTheDashboardAlsoSpells - staticNames())
    assert not offScreen, f"{offScreen} is no longer in the dashboard files. Update the guide pages and titlesTheDashboardAlsoSpells together."


def testEveryBoldNameIsOnScreen():
    known = schemaNames() | staticNames()
    problems = []
    for page in guidePages():
        for mark in unknownMarks(page.read_text(encoding="utf-8"), known):
            problems.append(f"{page.relative_to(repoDir).as_posix()}: **{mark}**")
    assert not problems, (
        "Bold on a guide page must be the exact name of something on a Plinkathon screen (a settings title or a name in "
        "plinkathon/static). Not found:\n  " + "\n  ".join(problems) + "\nUse italics for another product's name and code for text to type."
    )


def entryPointProblems():
    """The README and the Windows zip's START-HERE text must both lead to the guide, and the zip's address must be the project's."""
    problems = []
    if "docs/guide/README.md" not in (repoDir / "README.md").read_text(encoding="utf-8"):
        problems.append("README.md does not link docs/guide/README.md")
    startHere = (repoDir / "packaging" / "startHere.txt").read_text(encoding="utf-8")
    addresses = re.findall(r"\S+docs/guide/README\.md", startHere)
    if not addresses:
        problems.append("packaging/startHere.txt does not name docs/guide/README.md")
    problems.extend(f"packaging/startHere.txt: {found} does not start with {sourceUrl}" for found in addresses if not found.startswith(sourceUrl))
    return problems


def testLinksAndImagesResolve():
    problems = []
    for page in guidePages():
        text = stripCode(page.read_text(encoding="utf-8"))
        for isImage, target in linkTarget.findall(text):
            if re.match(r"[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
                if isImage:
                    problems.append(f"{page.name}: image {target} is a web address")
                continue
            path, _, anchor = target.partition("#")
            destination = (page.parent / path).resolve() if path else page
            if not destination.exists():
                problems.append(f"{page.name}: {target} does not exist")
            elif anchor and destination.suffix == ".md" and anchor not in anchorsIn(destination):
                problems.append(f"{page.name}: {target} has no such heading")
    index = (guideDir / "README.md").read_text(encoding="utf-8")
    for page in guidePages():
        if page.name != "README.md" and f"]({page.name})" not in index and f"]({page.name}#" not in index:
            problems.append(f"README.md does not link {page.name}")
    problems.extend(entryPointProblems())
    assert not problems, "\n".join(problems)


def testEveryPageHasStepsResultsAndACheckedDate():
    pages = stepPages()
    assert pages, "no step pages in docs/guide"
    numbered = [page.name for page in pages if re.match(r"\d\d-", page.name)]
    assert numbered == numberedPages, f"The guide's numbered pages changed: {numbered}. Change numberedPages in this test on purpose when a page is added, renamed or dropped."
    problems = []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        steps = stepsOf(text)
        if not steps:
            problems.append(f"{page.name}: no numbered steps")
        if not boldMark.search(stripCode(text)):
            problems.append(f"{page.name}: names nothing on a Plinkathon screen")
        problems.extend(f"{page.name}: step without 'should see': {step[:60]}" for step in steps if "should see" not in step.lower())
        headings = heading.findall(fencedBlock.sub("", text))
        if not headings or headings[-1][1] != "What was checked":
            problems.append(f"{page.name}: the last heading is not 'What was checked'")
            continue
        checked = text[text.rindex("What was checked"):]
        if not isoDate.search(checked) or not re.search(r"\b(read|run)\b", checked):
            problems.append(f"{page.name}: 'What was checked' needs a date and the word read or run")
    assert not problems, "\n".join(problems)


def testNoBannedText():
    emDash = "\u2014"
    # Built from pieces so a search of tests/ for home paths does not match this file.
    homePaths = re.compile(r"[A-Za-z]:[\\/]" + "Us" + "ers" + r"[\\/]|/" + "Us" + "ers/|/ho" + "me/")
    rule = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
    problems = []
    for page in guidePages():
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            if emDash in line:
                problems.append(f"{page.name}:{number}: em dash")
            if rule.match(line):
                problems.append(f"{page.name}:{number}: horizontal rule")
            if homePaths.search(line):
                problems.append(f"{page.name}:{number}: home path")
    assert not problems, "\n".join(problems)


def testTwitchPageKeepsItsAddress():
    assert (guideDir / "twitch.md").is_file(), "docs/guide/twitch.md moved: the dashboard and older copies link to it"
    assert "docs/guide/twitch.md" in (staticDir / "twitchcard.js").read_text(encoding="utf-8")
