# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one validator for custom entrance and exit keyframes.

Pure: it returns a message or None and prints nothing. config.py runs it on every load path
(save, import, startup) and the keyframes check route runs it for the dashboard. The messages
say which field and which frame to fix and what to write instead.
"""

from __future__ import annotations

import json

fieldTitles = {"enter": "Entrance keyframes", "exit": "Exit keyframes"}
maxBytes = 4096
minFrames = 2
maxFrames = 12
frameKeys = ("opacity", "transform", "filter", "clipPath", "offset", "easing")
# The separate scale, rotate and translate properties reach Chrome in 104, one release past OBS 30.
separateTransforms = {"scale": "1.2", "rotate": "10deg", "translate": "0px, 40px"}
timingKeys = ("duration", "delay", "iterations", "fill", "direction")
easingNames = ("smooth", "snappy", "bounce", "gentle", "linear")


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
        return f"{where}{key} can't be animated here. Use {', '.join(frameKeys[:-1])} or {frameKeys[-1]}."
    return valueProblem(where, key, value)


def valueProblem(where: str, key: str, value) -> str | None:
    """Filled in with the per-value rules."""
    return None


def frameProblem(title: str, number: int, frame) -> str | None:
    where = f"{title}, frame {number}: "
    if not isinstance(frame, dict):
        return where + 'each frame must be in curly braces, like {"opacity": 1}.'
    for key, value in frame.items():
        message = keyProblem(where, key, value)
        if message:
            return message
    return None


def framesProblem(title: str, frames) -> str | None:
    if not isinstance(frames, list):
        return f"{title} must be a list of frames in square brackets, like the example in the empty field."
    if not minFrames <= len(frames) <= maxFrames:
        return f"{title} need {minFrames} to {maxFrames} frames. These have {len(frames)}."
    for number, frame in enumerate(frames, 1):
        message = frameProblem(title, number, frame)
        if message:
            return message
    return None


def problem(text: str, kind: str) -> str | None:
    """None when the text is empty or good, otherwise the message to show. kind is enter or exit."""
    if not text.strip():
        return None
    title = fieldTitles[kind]
    if len(text.encode("utf-8", "replace")) > maxBytes:
        return f"{title} are over {maxBytes // 1024} KB. Use fewer frames or shorter values."
    frames, message = parseFrames(text, title)
    return message or framesProblem(title, frames)
