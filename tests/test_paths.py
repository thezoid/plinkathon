# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the data folder is decided, and what a start that can't work does."""

import os
import socket
import subprocess
import sys
import time

import httpx
import pytest

from plinkathon import paths
from plinkathon.__main__ import claimPort, main, serve
from plinkathon.config import SettingsStore
from plinkathon.engine import Engine

from conftest import freePort, repoRoot, startLimitS, waitForHealth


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


@pytest.mark.parametrize("host", ["127.0.0.1", "0.0.0.0", "::1", "::"])
def testClaimPortHoldsAFreePort(host):
    if ":" in host and not socket.has_ipv6:
        pytest.skip("no IPv6 on this machine")
    port = freePort()
    listener, problem = claimPort(host, port)
    assert problem is None
    with listener:
        assert listener.getsockname()[1] == port
        again, message = claimPort(host, port)
    assert again is None
    assert f"Port {port} is already in use" in message


@pytest.mark.parametrize("host, wantsDualStack", [("::", True), ("::1", False), ("127.0.0.1", False), ("0.0.0.0", False)])
def testOnlyTheWildcardIPv6HostAsksForDualStack(monkeypatch, host, wantsDualStack):
    asked = {}

    def fakeCreateServer(address, **options):
        asked.update(options)
        return socket.socket()

    monkeypatch.setattr(socket, "create_server", fakeCreateServer)
    listener, problem = claimPort(host, 1)
    listener.close()
    assert problem is None
    assert asked["dualstack_ipv6"] == (wantsDualStack and sys.platform != "win32" and socket.has_dualstack_ipv6())


@pytest.mark.parametrize("value, expected", [(None, "127.0.0.1"), ("", "127.0.0.1"), (" ", "127.0.0.1"), ("0.0.0.0", "0.0.0.0")])
def testAnEmptyHostNeverOpensTheAppToTheNetwork(monkeypatch, tmp_path, value, expected):
    """An empty host would bind every interface. PowerShell 7 leaves one behind when a script sets the variable to $null."""
    monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path / "data"))
    monkeypatch.delenv("PLINKATHON_HOST", raising=False)
    if value is not None:
        monkeypatch.setenv("PLINKATHON_HOST", value)
    asked = []
    monkeypatch.setattr("plinkathon.__main__.claimPort", lambda host, port: (asked.append(host), (None, "stopped by the test"))[1])
    with pytest.raises(SystemExit):
        serve()
    assert asked == [expected]


@pytest.mark.skipif(sys.platform == "win32" or not socket.has_dualstack_ipv6(), reason="dual-stack is only asked for off Windows")
def testWildcardIPv6HostStillTakesIPv4Clients():
    port = freePort()
    listener, problem = claimPort("::", port)
    assert problem is None
    with listener:
        assert listener.getsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY) == 0
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            pass


def testClaimPortNamesAPortThatIsInUse():
    with socket.create_server(("127.0.0.1", 0)) as holder:
        port = holder.getsockname()[1]
        listener, message = claimPort("127.0.0.1", port)
    assert listener is None
    assert f"Port {port} is already in use" in message
    assert "PLINKATHON_PORT" in message


def testSecondCopyStopsBeforeTouchingTheFirstCopysFiles(startServer, tmp_path):
    dataFolder = tmp_path / "shared"
    process, port = startServer(dataFolder)
    queueFile = dataFolder / "queue.json"
    queueFile.write_text("[ ]", encoding="utf-8")  # valid but unusual: any rewrite changes the bytes
    before = {name: (dataFolder / name).read_bytes() for name in ("settings.json", "queue.json")}
    environment = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_DATA": str(dataFolder), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0"}
    second = subprocess.run([sys.executable, "-m", "plinkathon"], cwd=str(tmp_path), env=environment, capture_output=True, text=True, timeout=startLimitS)
    assert {name: (dataFolder / name).read_bytes() for name in before} == before
    assert httpx.get(f"http://127.0.0.1:{port}/api/health").status_code == 200
    assert second.returncode == 1
    assert f"Port {port} is already in use" in second.stdout


@pytest.mark.parametrize("value", ["70000", "0", "-1", "abc", ""])
def testBadPortSettingGetsTheFriendlyMessage(monkeypatch, tmp_path, capsys, value):
    monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("PLINKATHON_PORT", value)
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert "PLINKATHON_PORT must be a number from 1 to 65535" in capsys.readouterr().out
    assert not (tmp_path / "data").exists()


def testTwoCopiesStartedTogetherRunStartupOnce(tmp_path):
    marker = tmp_path / "startups.txt"
    wrapper = tmp_path / "countedStart.py"
    wrapper.write_text(
        """import os
from plinkathon.__main__ import main
from plinkathon.engine import Engine

realStart = Engine.start


async def countedStart(self):
    with open(os.environ["STARTUP_MARKER"], "a") as marker:
        print("started", file=marker)
    await realStart(self)


Engine.start = countedStart
main()
""",
        encoding="utf-8",
    )
    port = freePort()
    environment = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_DATA": str(tmp_path / "data"), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0", "STARTUP_MARKER": str(marker)}
    logPaths = [tmp_path / "copyA.log", tmp_path / "copyB.log"]
    logFiles = [open(logPath, "wb") for logPath in logPaths]
    copies = [subprocess.Popen([sys.executable, str(wrapper)], cwd=str(tmp_path), env=environment, stdout=logFile, stderr=subprocess.STDOUT) for logFile in logFiles]
    try:
        end = time.time() + startLimitS
        while time.time() < end and all(copy.poll() is None for copy in copies):
            time.sleep(0.05)
        running = [index for index, copy in enumerate(copies) if copy.poll() is None]
        assert len(running) == 1, "exactly one copy should still be running"
        winner = running[0]
        waitForHealth(copies[winner], port, logPaths[winner])
        assert copies[1 - winner].returncode == 1
        assert marker.read_text(encoding="utf-8").split() == ["started"]
    finally:
        for copy in copies:
            copy.kill()
            copy.wait()
        for logFile in logFiles:
            logFile.close()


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
    monkeypatch.setattr("plinkathon.__main__.claimPort", lambda host, port: (socket.socket(), None))
    monkeypatch.setattr("uvicorn.Server.run", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert "RuntimeError: boom" in capsys.readouterr().err
    assert len(busyPortStart) == 1


@pytest.fixture
def freePortStart(monkeypatch, tmp_path):
    """A start on a free port. Records how often main() waited for Enter."""
    port = freePort()
    monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("PLINKATHON_PORT", str(port))
    monkeypatch.setenv("PLINKATHON_HOST", "127.0.0.1")
    monkeypatch.setenv("PLINKATHON_OPEN_BROWSER", "0")
    waits = []
    monkeypatch.setattr("builtins.input", lambda *args: waits.append(args) or "")
    monkeypatch.setattr(sys, "stdin", FakeTerminal())
    return port, waits


def fakeServerRun(started, interrupted):
    def run(self, sockets=None):
        self.started = started
        if interrupted:
            raise KeyboardInterrupt

    return run


def assertPortIsFree(port):
    with socket.create_server(("127.0.0.1", port)):
        pass


@pytest.mark.parametrize("frozen", [False, True], ids=["python", "frozen"])
def testCtrlCAfterStartReturnsQuietlyWithoutWaiting(monkeypatch, freePortStart, frozen):
    port, waits = freePortStart
    monkeypatch.setattr(paths, "isFrozen", lambda: frozen)
    monkeypatch.setattr("uvicorn.Server.run", fakeServerRun(started=True, interrupted=True))
    try:
        main()
    except KeyboardInterrupt:
        pytest.fail("Ctrl+C after start must end main() quietly")
    assert waits == []
    assertPortIsFree(port)


def testSettingsThatCannotBeOpenedStopTheStartBeforeTheServerRuns(monkeypatch, freePortStart, tmp_path, capsys):
    """From inside the server's start-up, the message would be lost in a traceback."""
    (tmp_path / "data" / "settings.json").mkdir(parents=True)  # a folder can't be opened as a file on any system
    monkeypatch.setattr("uvicorn.Server.run", lambda *args, **kwargs: pytest.fail("the server ran"))
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert "[plinkathon] settings.json could not be opened (" in capsys.readouterr().out
    assertPortIsFree(freePortStart[0])


def testStartThatNeverFinishedExitsWithUvicornsFailureCode(monkeypatch, freePortStart):
    port, waits = freePortStart
    monkeypatch.setattr(paths, "isFrozen", lambda: False)
    monkeypatch.setattr("uvicorn.Server.run", fakeServerRun(started=False, interrupted=False))
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 3
    assert waits == []
    assertPortIsFree(port)


def testFrozenStartThatNeverFinishedWaitsForEnterOnce(monkeypatch, freePortStart):
    port, waits = freePortStart
    monkeypatch.setattr(paths, "isFrozen", lambda: True)
    monkeypatch.setattr("uvicorn.Server.run", fakeServerRun(started=False, interrupted=False))
    with pytest.raises(SystemExit) as stopped:
        main()
    assert stopped.value.code == 1
    assert len(waits) == 1
    assertPortIsFree(port)


def testRealCtrlCAfterStartEndsWithExitZeroAndNoTraceback(tmp_path):
    """The wrapper raises SIGINT inside the child once /api/health answers, which is what Ctrl+C does
    to a console copy, without sending a console event that could reach the test runner."""
    wrapper = tmp_path / "interruptedStart.py"
    wrapper.write_text(
        """import os
import signal
import threading
import time

import httpx

from plinkathon.__main__ import main


def interruptWhenUp():
    url = "http://127.0.0.1:" + os.environ["PLINKATHON_PORT"] + "/api/health"
    for _ in range(200):
        try:
            if httpx.get(url, timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    signal.raise_signal(signal.SIGINT)


threading.Thread(target=interruptWhenUp, daemon=True).start()
main()
print("main returned")
""",
        encoding="utf-8",
    )
    port = freePort()
    environment = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_DATA": str(tmp_path / "data"), "PLINKATHON_PORT": str(port), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_OPEN_BROWSER": "0"}
    finished = subprocess.run([sys.executable, str(wrapper)], cwd=str(tmp_path), env=environment, capture_output=True, text=True, timeout=startLimitS)
    assert finished.returncode == 0, finished.stdout + finished.stderr
    assert "Traceback" not in finished.stderr
    assert "main returned" in finished.stdout
    assertPortIsFree(port)
