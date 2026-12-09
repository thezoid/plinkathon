# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sound files in the data folder's sounds directory.

A client supplied name is never joined to a folder path: it is checked by
fileNameProblem and then matched against a directory listing, and only the
listing's own entry is ever opened.
"""

from __future__ import annotations

import os
from pathlib import Path

from .filenames import fileNameProblem

soundTypes = {".wav": "audio/wav", ".ogg": "audio/ogg"}
soundHeaders = {
    "Cache-Control": "no-cache",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
}


def hasSoundExtension(name: str) -> bool:
    return os.path.splitext(name)[1].lower() in soundTypes


def soundEntries(folder: Path) -> list[os.DirEntry]:
    """Regular files with a sound extension, sorted by lower-cased name. Symlinks are skipped."""
    if not folder.is_dir():
        return []
    with os.scandir(folder) as found:
        entries = [e for e in found if hasSoundExtension(e.name) and e.is_file(follow_symlinks=False)]
    return sorted(entries, key=lambda e: e.name.lower())


def soundStatus(entry: os.DirEntry) -> str:
    """badName when the name breaks the rule (the file is never opened), else ok."""
    if fileNameProblem(entry.name, tuple(soundTypes)):
        return "badName"
    return "ok"


def findSound(folder: Path, name: str) -> Path | None:
    """The one place that decides what /sounds/{name} serves.

    A name that breaks the rule finds nothing. Otherwise the entry with exactly that
    name wins, then the first that matches ignoring case, and only if it is "ok".
    """
    if fileNameProblem(name, tuple(soundTypes)):
        return None
    entries = soundEntries(folder)
    match = next((e for e in entries if e.name == name), None)
    match = match or next((e for e in entries if e.name.lower() == name.lower()), None)
    if match is None or soundStatus(match) != "ok":
        return None
    return Path(match.path)
