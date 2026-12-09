# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one validator for custom entrance and exit keyframes.

Pure: it returns a message or None and prints nothing. config.py runs it on every load path
(save, import, startup) and the keyframes check route runs it for the dashboard. The messages
say which field and which frame to fix and what to write instead.
"""

from __future__ import annotations

import json
import re
from typing import NamedTuple

fieldTitles = {"enter": "Entrance keyframes", "exit": "Exit keyframes"}
maxBytes = 4096
minFrames = 2
maxFrames = 12
frameKeys = ("opacity", "transform", "filter", "clipPath", "offset", "easing")
# The separate scale, rotate and translate properties reach Chrome in 104, one release past OBS 30.
separateTransforms = {"scale": "1.2", "rotate": "10deg", "translate": "0px, 40px"}
timingKeys = ("duration", "delay", "iterations", "fill", "direction")
easingNames = ("smooth", "snappy", "bounce", "gentle", "linear")
# Text that could load a resource or break out of a value. Checked on the parsed strings.
blockedTokens = ("url(", "var(", "attr(", "image-set", "@", ";", "{", "}", "\\", "/*")
maxFunctions = 8
unitsText = "a number with px, %, deg, rad or turn"


class Spec(NamedTuple):
    """One allowed function. caps maps a unit to the largest size accepted ("" is unitless).

    A unitless 0 is always fine where caps has no "" entry. signed False refuses negatives.
    floor is the smallest size accepted.
    """

    minArgs: int
    maxArgs: int
    caps: dict
    signed: bool = True
    floor: float = 0.0


# The one table of caps. Research: 04-RESEARCH.md, Pattern 5.
lengthCaps = {"px": 3000, "%": 300}
angleCaps = {"deg": 3600, "rad": 62.83, "turn": 10}
skewCaps = {"deg": 80, "rad": 1.39, "turn": 0.22}
amountCaps = {"": 4, "%": 400}
shareCaps = {"": 1, "%": 100}
edgeCaps = {"px": 3000, "%": 100}
transformSpecs = {
    "translate": Spec(1, 2, lengthCaps), "translateX": Spec(1, 1, lengthCaps), "translateY": Spec(1, 1, lengthCaps),
    "scale": Spec(1, 2, {"": 4}), "scaleX": Spec(1, 1, {"": 4}), "scaleY": Spec(1, 1, {"": 4}),
    "rotate": Spec(1, 1, angleCaps), "rotateX": Spec(1, 1, angleCaps), "rotateY": Spec(1, 1, angleCaps), "rotateZ": Spec(1, 1, angleCaps),
    "skew": Spec(1, 2, skewCaps), "skewX": Spec(1, 1, skewCaps), "skewY": Spec(1, 1, skewCaps),
    "perspective": Spec(1, 1, {"px": 10000}, False, 100),
}
filterSpecs = {
    "blur": Spec(1, 1, {"px": 40}, False),
    "brightness": Spec(1, 1, amountCaps, False), "contrast": Spec(1, 1, amountCaps, False), "saturate": Spec(1, 1, amountCaps, False),
    "grayscale": Spec(1, 1, shareCaps, False), "invert": Spec(1, 1, shareCaps, False),
    "sepia": Spec(1, 1, shareCaps, False), "opacity": Spec(1, 1, shareCaps, False),
    "hue-rotate": Spec(1, 1, angleCaps),
}
clipSpecs = {"inset": Spec(1, 4, edgeCaps, False), "circle": Spec(1, 3, edgeCaps, False)}
specTables = {"transform": transformSpecs, "filter": filterSpecs, "clipPath": clipSpecs}

# CSS reads ASCII digits and ASCII spaces only, but \d matches more and \s adds the vertical tab in Python,
# so every pattern and strip uses ASCII digits and this one whitespace set (no \s anywhere).
asciiSpace = " \t\r\n\f"
ws = r"[ \t\r\n\f]"
spacePattern = ws + "+"
numberToken = re.compile(r"^(-?(?:\d+(?:\.\d+)?|\.\d+))(px|%|deg|rad|turn)?$", re.ASCII)
callPattern = re.compile(rf"{ws}*([A-Za-z][A-Za-z0-9-]*)\(([^()]*)\)", re.ASCII)
numberText = r"(-?(?:\d+(?:\.\d+)?|\.\d+))"
cubicPattern = re.compile(rf"^cubic-bezier\({ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*\)$", re.ASCII)
stepsPattern = re.compile(rf"^steps\({ws}*(\d+){ws}*(?:,{ws}*(?:start|end){ws}*)?\)$", re.ASCII)


class RefusedConstant(ValueError):
    """json.loads accepts NaN and Infinity, which JSON.parse in the overlay throws on."""


def refuseConstant(name: str):
    raise RefusedConstant(name)


def badJsonMessage(title: str, error: json.JSONDecodeError) -> str:
    return f"{title} aren't valid JSON (line {error.lineno}, column {error.colno}). Check for a missing comma, quote or bracket there."


def parseFrames(text: str, title: str):
    """Returns (parsed, None) or (None, message)."""
    try:
        return json.loads(text, parse_constant=refuseConstant), None
    except RefusedConstant as err:
        error = json.JSONDecodeError("constant", text, max(text.find(err.args[0]), 0))
    except json.JSONDecodeError as err:
        error = err
    except (ValueError, RecursionError):
        error = json.JSONDecodeError("unreadable", text, 0)
    return None, badJsonMessage(title, error)


def keyProblem(where: str, key: str, value) -> str | None:
    if key in separateTransforms:
        return f"{where}{key} is not supported in OBS 30. Put it inside transform, like transform: {key}({separateTransforms[key]})."
    if key in timingKeys:
        return f"{where}{key} comes from the length and easing fields, not from keyframes. Remove it."
    if key not in frameKeys:
        return f"{where}{shown(key)} can't be animated here. Use {', '.join(frameKeys[:-1])} or {frameKeys[-1]}."
    return valueProblem(where, key, value)


def valueProblem(where: str, key: str, value) -> str | None:
    if isinstance(value, str):
        text = value.lower()
        token = next((t for t in blockedTokens if t in text), None)
        if token:
            return f"{where}{key} can't contain {token}. Keyframes take plain numbers with px, %, deg, rad or turn."
    if key == "opacity":
        return None if isNumber(value) and 0 <= value <= 1 else where + "opacity must be a number from 0 to 1."
    if key == "offset":
        return None if isNumber(value) and 0 <= value <= 1 else where + offsetCopy
    if key == "easing":
        return None if easingFine(value) else where + easingCopy
    return shapeProblem(where, key, value)


def isNumber(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def easingFine(value) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip(asciiSpace)  # the overlay trims the same way before it looks the name up
    if text in easingNames:
        return True
    cubic = cubicPattern.match(text)
    if cubic:
        return all(0 <= float(cubic.group(i)) <= 1 for i in (1, 3))
    steps = stepsPattern.match(text)
    return bool(steps) and 1 <= int(steps.group(1)) <= 60


def shown(text) -> str:
    text = str(text).strip()
    return (text[:40] + "...") if len(text) > 40 else (text or '""')


def badNumber(where: str, key: str, text) -> str:
    return f"{where}{shown(text)} in {key} needs {unitsText}."


def findSpec(table: dict, name: str) -> Spec | None:
    return next((spec for known, spec in table.items() if known.lower() == name.lower()), None)


def splitCalls(text: str):
    """The name(args) calls in a value, or None when anything else is in it."""
    calls, position = [], 0
    while position < len(text.rstrip(asciiSpace)):
        found = callPattern.match(text, position)
        if not found:
            return None
        calls.append((found.group(1), found.group(2)))
        position = found.end()
    return calls


def shapeProblem(where: str, key: str, value) -> str | None:
    """transform, filter and clipPath: the word none, or a short list of allowed functions."""
    if not isinstance(value, str):
        return badNumber(where, key, json.dumps(value))
    if value.strip(asciiSpace).lower() == "none":
        return None
    calls = splitCalls(value)
    if not calls or (key == "clipPath" and len(calls) > 1):
        return badNumber(where, key, value)
    if len(calls) > maxFunctions:
        return f"{where}{key} with {len(calls)} functions is past the limit of {maxFunctions}. Use fewer functions."
    for name, args in calls:
        message = callProblem(where, key, name, args)
        if message:
            return message
    return None


def splitSpaces(text: str) -> list[str]:
    return [word for word in re.split(spacePattern, text) if word]


def argTokens(name: str, args: str) -> list[str]:
    """The arguments of one call: comma separated, except inset and circle which use spaces and 'at'."""
    if name.lower() == "inset":
        return splitSpaces(args)
    if name.lower() == "circle":
        parts = re.split(rf"{spacePattern}at{spacePattern}", args.strip(asciiSpace), maxsplit=1)
        radius, position = splitSpaces(parts[0]), splitSpaces(parts[1]) if len(parts) > 1 else []
        return radius + position if len(radius) == 1 and len(position) in (0, 2) else [""]
    return [part.strip(asciiSpace) for part in args.split(",")]


def callProblem(where: str, key: str, name: str, args: str) -> str | None:
    table = specTables[key]
    spec = findSpec(table, name)
    if spec is None:
        return f"{where}{name}() isn't allowed in {key}. Allowed: {', '.join(table)}."
    tokens = argTokens(name, args)
    if not spec.minArgs <= len(tokens) <= spec.maxArgs:
        return badNumber(where, key, f"{name}({args})")
    for token in tokens:
        outcome = argProblem(token, spec)
        if outcome == "number":
            return badNumber(where, key, f"{name}({args})")
        if outcome:
            return f"{where}{name}({args.strip()}) is past the limit of {outcome}. Use a smaller value."
    return None


def argProblem(token: str, spec: Spec) -> str | None:
    """None when fine, "number" for a bad number or unit, otherwise the limit that was passed, as text."""
    found = numberToken.match(token)
    if not found:
        return "number"
    size, unit = float(found.group(1)), found.group(2) or ""
    if abs(size) < spec.floor or (size < 0 and not spec.signed):
        return "number"
    if unit not in spec.caps:
        return None if unit == "" and size == 0 else "number"
    return f"{spec.caps[unit]:g}{unit}" if abs(size) > spec.caps[unit] else None


offsetCopy = "offset must be a number from 0 to 1, and not smaller than the frame before."
easingCopy = "easing must be smooth, snappy, bounce, gentle, linear, cubic-bezier(...) or steps(...)."


def frameProblem(title: str, number: int, frame) -> str | None:
    where = f"{title}, frame {number}: "
    if not isinstance(frame, dict):
        return where + 'each frame must be in curly braces, like {"opacity": 1}.'
    for key, value in frame.items():
        message = keyProblem(where, key, value)
        if message:
            return message
    return None


def offsetOrderProblem(title: str, frames: list) -> str | None:
    previous = 0
    for number, frame in enumerate(frames, 1):
        if "offset" not in frame:
            continue
        if frame["offset"] < previous:
            return f"{title}, frame {number}: {offsetCopy}"
        previous = frame["offset"]
    return None


def visibleProblem(title: str, kind: str, frames: list) -> str | None:
    """An entrance must end on the visible board and an exit must start from it, or the board stays invisible."""
    frame = frames[-1] if kind == "enter" else frames[0]
    if frame.get("opacity", 1) >= 1:
        return None
    if kind == "enter":
        return f"{title}, last frame: leave out opacity or set it to 1, so the board ends up visible."
    return f"{title}, first frame: leave out opacity or set it to 1, so the exit starts from the visible board."


def framesProblem(title: str, kind: str, frames) -> str | None:
    if not isinstance(frames, list):
        return f"{title} must be a list of frames in square brackets, like the example in the empty field."
    if not minFrames <= len(frames) <= maxFrames:
        return f"{title} need {minFrames} to {maxFrames} frames. These have {len(frames)}."
    for number, frame in enumerate(frames, 1):
        message = frameProblem(title, number, frame)
        if message:
            return message
    return offsetOrderProblem(title, frames) or visibleProblem(title, kind, frames)


def problem(text: str, kind: str) -> str | None:
    """None when the text is empty or good, otherwise the message to show. kind is enter or exit."""
    if not text.strip():
        return None
    title = fieldTitles[kind]
    if len(text.encode("utf-8", "replace")) > maxBytes:
        return f"{title} are over {maxBytes // 1024} KB. Use fewer frames or shorter values."
    frames, message = parseFrames(text, title)
    return message or framesProblem(title, kind, frames)
