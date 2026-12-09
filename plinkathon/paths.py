# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where Plinkathon keeps its files. This is the only module that checks sys.frozen.

The folder is decided when the app starts, not when a module is imported, so a
test or a start script can set PLINKATHON_DATA after the imports.

Order:
  1. PLINKATHON_DATA, when set and not empty
  2. the exe (frozen build): a data folder next to it if one exists, else Plinkathon under LOCALAPPDATA
  3. the Python install: data in the current folder
"""

import os
import sys
import tempfile
from pathlib import Path


def isFrozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resolveDataDir(env, frozen: bool, exePath: str, cwd: str) -> tuple[Path, str]:
    """Returns the data folder and a short plain reason for it. Never creates anything."""
    override = (env.get("PLINKATHON_DATA") or "").strip()
    if override:
        return Path(cwd) / Path(override).expanduser(), "PLINKATHON_DATA"
    if not frozen:
        return Path(cwd) / "data", "the current folder"
    besideExe = Path(exePath).parent / "data"
    if besideExe.is_dir():
        return besideExe, "next to the exe"
    profile = env.get("LOCALAPPDATA")
    if profile:
        return Path(profile) / "Plinkathon", "your Windows profile"
    return besideExe, "next to the exe (LOCALAPPDATA is not set)"


def dataDirWithReason() -> tuple[Path, str]:
    return resolveDataDir(os.environ, isFrozen(), sys.executable, os.getcwd())


def dataDir() -> Path:
    return dataDirWithReason()[0]


def folderProblem(folder: Path) -> str | None:
    """None when the folder exists (or was just created) and a file can be written in it.

    It never picks another folder: that would split a streamer's settings, queue and results in two.
    """
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder):
            pass
    except OSError:
        return (
            f"Plinkathon can't write to {folder}. "
            "Move that folder somewhere you can write, or set PLINKATHON_DATA to another folder."
        )
    return None
