# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the data folder is decided, and what a start that can't work does."""

import httpx
import pytest

from plinkathon import paths
from plinkathon.config import SettingsStore
from plinkathon.engine import Engine


def resolve(env, frozen, exeFolder, cwd):
    return paths.resolveDataDir(env, frozen, str(exeFolder / "plinkathon.exe"), str(cwd))


@pytest.fixture
def folders(tmp_path):
    exeFolder, cwd, profile = tmp_path / "exe", tmp_path / "cwd", tmp_path / "profile"
    for folder in (exeFolder, cwd, profile):
        folder.mkdir()
    return exeFolder, cwd, profile


def testEnvironmentValueWinsEvenWhenFrozenWithDataBesideTheExe(folders, tmp_path):
    exeFolder, cwd, profile = folders
    (exeFolder / "data").mkdir()
    chosen = tmp_path / "chosen"
    folder, reason = resolve({"PLINKATHON_DATA": str(chosen), "LOCALAPPDATA": str(profile)}, True, exeFolder, cwd)
    assert folder == chosen
    assert "PLINKATHON_DATA" in reason


@pytest.mark.parametrize("empty", ["", "   "])
def testEmptyEnvironmentValueCountsAsUnset(folders, empty):
    exeFolder, cwd, profile = folders
    assert resolve({"PLINKATHON_DATA": empty}, False, exeFolder, cwd)[0] == cwd / "data"


def testRelativeEnvironmentValueBecomesAbsolute(folders):
    exeFolder, cwd, profile = folders
    folder, _ = resolve({"PLINKATHON_DATA": "mine"}, False, exeFolder, cwd)
    assert folder == cwd / "mine"
    assert folder.is_absolute()


def testFrozenUsesDataBesideTheExeWhenItExists(folders):
    exeFolder, cwd, profile = folders
    (exeFolder / "data").mkdir()
    folder, reason = resolve({"LOCALAPPDATA": str(profile)}, True, exeFolder, cwd)
    assert folder == exeFolder / "data"
    assert "next to the exe" in reason


def testFrozenWithoutDataBesideTheExeUsesTheWindowsProfile(folders):
    exeFolder, cwd, profile = folders
    folder, reason = resolve({"LOCALAPPDATA": str(profile)}, True, exeFolder, cwd)
    assert folder == profile / "Plinkathon"
    assert "profile" in reason


def testFrozenWithoutLocalAppDataFallsBackBesideTheExe(folders):
    exeFolder, cwd, profile = folders
    assert resolve({}, True, exeFolder, cwd)[0] == exeFolder / "data"


def testPythonInstallUsesTheWorkingDirectoryWhateverLocalAppDataSays(folders):
    exeFolder, cwd, profile = folders
    (exeFolder / "data").mkdir()
    folder, reason = resolve({"LOCALAPPDATA": str(profile)}, False, exeFolder, cwd)
    assert folder == cwd / "data"
    assert "current folder" in reason


def testDefaultFolderFollowsTheEnvironmentAfterImport(monkeypatch, tmp_path):
    monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path / "late"))
    assert Engine().root == tmp_path / "late"
    assert SettingsStore().path == tmp_path / "late" / "settings.json"


def sendEvent(port, body):
    reply = httpx.post(f"http://127.0.0.1:{port}/api/events", json=body)
    assert reply.status_code == 200, reply.text


def testRealProcessKeepsEveryFileInOneDataFolder(startServer, tmp_path):
    cwd = tmp_path / "empty"
    cwd.mkdir()
    process, port = startServer(None, cwd=cwd)
    sendEvent(port, {"type": "sub", "user": "boardOn"})
    reply = httpx.put(f"http://127.0.0.1:{port}/api/settings", json={"board": {"enabled": False}})
    assert reply.status_code == 200, reply.text
    sendEvent(port, {"type": "sub", "user": "boardOff"})
    assert [entry.name for entry in cwd.iterdir()] == ["data"]
    inData = {entry.name for entry in (cwd / "data").iterdir()}
    assert {"queue.json", "results.jsonl", "settings.json"} <= inData
    assert "boardOff" in (cwd / "data" / "results.jsonl").read_text(encoding="utf-8")
