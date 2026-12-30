# SPDX-License-Identifier: AGPL-3.0-or-later
"""One plain file name rule for themes and sounds, decided from the name alone.

Nothing here touches the filesystem, so a hostile name is refused before anything
stats or opens it.
"""

from __future__ import annotations

import re

plainName = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]*$")
deviceNames = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
maxNameLength = 64


def fileNameProblem(name: str, extensions: tuple[str, ...]) -> str | None:
    """None when the name is usable, else "long", "plain" or "reserved".

    The allowlist already rules out separators, colons, control characters and a
    leading dot, so the device list only needs the plain Windows names. The device
    check mirrors ntpath: the part before the first dot, trailing spaces stripped.
    """
    if len(name) > maxNameLength:
        return "long"
    if not plainName.match(name) or not name.lower().endswith(extensions):
        return "plain"
    if name.partition(".")[0].rstrip(" ").upper() in deviceNames:
        return "reserved"
    return None


def problemMessage(problem: str, endings: str, example: str) -> str:
    """The sentence that tells the streamer what to change for a problem fileNameProblem found."""
    if problem == "long":
        return f"keep the file name to {maxNameLength} characters or fewer"
    if problem == "reserved":
        return f"Windows reserves that name, so rename the file, like {example}"
    return f"use a plain file name ending in {endings}, like {example}"
