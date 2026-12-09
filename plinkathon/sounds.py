# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sound files in the data folder's sounds directory.

A client supplied name is never joined to a folder path: it is checked by
fileNameProblem and then matched against a directory listing, and only the
listing's own entry is ever opened.
"""

from __future__ import annotations

import os
import struct
from pathlib import Path

from .filenames import fileNameProblem

soundTypes = {".wav": "audio/wav", ".ogg": "audio/ogg"}
soundHeaders = {
    "Cache-Control": "no-cache",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
}

# Provisional limits (03-CONTEXT.md, Sound files: size limit). Dashboard copy follows the
# values the listing returns, so each is one edit.
maxSoundBytes = 2 * 1024 * 1024
maxListed = 60
maxClipSeconds = 15

headBytes = 4096
tailBytes = 65536


def hasSoundExtension(name: str) -> bool:
    return os.path.splitext(name)[1].lower() in soundTypes


def soundEntries(folder: Path) -> list[os.DirEntry]:
    """Regular files with a sound extension, sorted by lower-cased name. Symlinks are skipped."""
    if not folder.is_dir():
        return []
    with os.scandir(folder) as found:
        entries = [e for e in found if hasSoundExtension(e.name) and e.is_file(follow_symlinks=False)]
    return sorted(entries, key=lambda e: e.name.lower())


def wavSeconds(head: bytes, fileSize: int) -> float | None:
    """Length from the RIFF chunks. None for no WAVE header, no data chunk or a zero byte rate."""
    if head[:4] != b"RIFF" or head[8:12] != b"WAVE":
        return None
    pos, byteRate = 12, 0
    while pos + 8 <= len(head):
        kind, size = head[pos : pos + 4], struct.unpack("<I", head[pos + 4 : pos + 8])[0]
        if kind == b"fmt " and size >= 16 and pos + 20 <= len(head):
            byteRate = struct.unpack("<I", head[pos + 16 : pos + 20])[0]
        if kind == b"data":
            # a streaming writer leaves the size at 0xFFFFFFFF, so the file size caps it
            return min(size, fileSize - pos - 8) / byteRate if byteRate else None
        pos += 8 + size + (size & 1)
    return None


def oggSeconds(head: bytes, tail: bytes) -> float | None:
    """Length from the last page's granule position. Vorbis and Opus only, None otherwise."""
    if head[:4] != b"OggS":
        return None
    last = tail.rfind(b"OggS")
    if last < 0 or len(tail) < last + 14:
        return None
    granule = struct.unpack("<q", tail[last + 6 : last + 14])[0]
    if granule < 0:
        return None
    if head[28:35] == b"\x01vorbis" and len(head) >= 44:
        rate = struct.unpack("<I", head[40:44])[0]
        return granule / rate if rate else None
    if head[28:36] == b"OpusHead" and len(head) >= 40:
        return max(granule - struct.unpack("<H", head[38:40])[0], 0) / 48000
    return None


def clipSeconds(path: str | os.PathLike, size: int) -> float | None:
    """Reads the first and last bytes once and returns seconds, or None when it is not WAV or Ogg audio."""
    try:
        with open(path, "rb") as stream:
            head = stream.read(headBytes)
            stream.seek(max(0, size - tailBytes))
            tail = stream.read(tailBytes)
    except OSError:
        return None
    if head[:4] == b"RIFF":
        return wavSeconds(head, size)
    return oggSeconds(head, tail)


def soundStatus(entry: os.DirEntry) -> str:
    """badName, tooBig, notAudio, tooLong or ok, each check only after the one before passed.

    The name is judged first and alone: a bad name is never stat-ed or opened.
    """
    if fileNameProblem(entry.name, tuple(soundTypes)):
        return "badName"
    size = entry.stat(follow_symlinks=False).st_size
    if size > maxSoundBytes:
        return "tooBig"
    seconds = clipSeconds(entry.path, size)
    if seconds is None:
        return "notAudio"
    return "tooLong" if seconds > maxClipSeconds else "ok"


def listSounds(folder: Path) -> dict:
    """What the dashboard shows: the first maxListed files with a status. No folder path in it."""
    entries = soundEntries(folder)
    files = [{"name": e.name, "size": e.stat(follow_symlinks=False).st_size, "status": soundStatus(e)} for e in entries[:maxListed]]
    limits = {"maxBytes": maxSoundBytes, "maxFiles": maxListed, "maxSeconds": maxClipSeconds}
    return {"files": files, "isTruncated": len(entries) > maxListed, "limits": limits}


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
