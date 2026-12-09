# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the data folder is decided, and what a start that can't work does."""

import os
import socket
import subprocess
import sys

import httpx
import pytest

from plinkathon import paths
from plinkathon.__main__ import main, portProblem
from plinkathon.config import SettingsStore
from plinkathon.engine import Engine

from conftest import freePort, repoRoot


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


def testFolderProblemCreatesAMissingFolderAndLeavesNothingBehind(tmp_path):
    folder = tmp_path / "a" / "b"
    assert paths.folderProblem(folder) is None
    assert folder.is_dir()
    assert list(folder.iterdir()) == []


def testFolderProblemNamesTheFolderAndTheSetting(tmp_path):
    blocker = tmp_path / "file.txt"
    blocker.write_text("x")
    message = paths.folderProblem(blocker / "data")
    assert str(blocker / "data") in message
    assert "PLINKATHON_DATA" in message


def testPortProblemIsNoneForAFreePort():
    assert portProblem("127.0.0.1", freePort()) is None


def testPortProblemNamesAPortThatIsInUse():
    with socket.create_server(("127.0.0.1", 0)) as holder:
        port = holder.getsockname()[1]
        message = portProblem("127.0.0.1", port)
    assert str(port) in message
    assert "PLINKATHON_PORT" in message


def testSecondCopyStopsBeforeTouchingTheFirstCopysFiles(startServer, tmp_path):
    dataFolder = tmp_path / "shared"
    process, port = startServer(dataFolder)
    queueFile = dataFolder / "queue.json"
    queueFile.write_text("[ ]", encoding="utf-8")  # valid but unusual: any rewrite changes the bytes
    before = {name: (dataFolder / name).read_bytes() for name in ("settings.json", "queue.json")}
    environment = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_DATA": str(dataFolder), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0"}
    second = subprocess.run([sys.executable, "-m", "plinkathon"], cwd=str(tmp_path), env=environment, capture_output=True, text=True, timeout=20)
    assert {name: (dataFolder / name).read_bytes() for name in before} == before
    assert httpx.get(f"http://127.0.0.1:{port}/api/health").status_code == 200
    assert second.returncode == 1
    assert str(port) in second.stdout


class FakeTerminal:
    def isatty(self):
        return True


@pytest.fixture
def busyPortStart(monkeypatch, tmp_path):
    """A start that must fail on a busy port. Records how often main() waited for Enter."""
    with socket.create_server(("127.0.0.1", 0)) as holder:
        monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path / "data"))
        monkeypatch.setenv("PLINKATHON_PORT", str(holder.getsockname()[1]))
        monkeypatch.setenv("PLINKATHON_OPEN_BROWSER", "0")
        waits = []
        monkeypatch.setattr("builtins.input", lambda *args: waits.append(args) or "")
        yield waits


def testFrozenStartWaitsForEnterOnceAfterAFailure(monkeypatch, busyPortStart):
    monkeypatch.setattr(paths, "isFrozen", lambda: True)
    monkeypatch.setattr(sys, "stdin", FakeTerminal())
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert len(busyPortStart) == 1


@pytest.mark.parametrize("frozen, stdin", [(False, FakeTerminal()), (True, None)], ids=["notFrozen", "stdinNotATerminal"])
def testOtherStartsExitWithoutWaiting(monkeypatch, busyPortStart, frozen, stdin):
    monkeypatch.setattr(paths, "isFrozen", lambda: frozen)
    monkeypatch.setattr(sys, "stdin", stdin)
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert busyPortStart == []


def testFrozenCrashPrintsTheTracebackThenWaits(monkeypatch, busyPortStart, capsys):
    monkeypatch.setattr(paths, "isFrozen", lambda: True)
    monkeypatch.setattr(sys, "stdin", FakeTerminal())
    monkeypatch.setattr("plinkathon.__main__.portProblem", lambda host, port: None)
    monkeypatch.setattr("uvicorn.run", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert "RuntimeError: boom" in capsys.readouterr().err
    assert len(busyPortStart) == 1
