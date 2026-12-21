# SPDX-License-Identifier: AGPL-3.0-or-later
import http.client
import os
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

import httpx
import pytest
from fakeeventsub import runInThread
from faketwitch import FakeTwitchApi
from fastapi.testclient import TestClient

from plinkathon.app import app
from plinkathon.engine import Engine

repoRoot = Path(__file__).resolve().parent.parent


def freePort() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class FakeClock:
    def __init__(self):
        self.now = 1_000_000

    def __call__(self):
        return self.now


class Receiver:
    """Fake downstream system (a subathon timer, Streamer.bot). Records every request."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.status = 200
        self.raises: type[Exception] | None = None  # set to an httpx error class to fail at the transport instead of answering

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.raises:
            raise self.raises("down", request=request)
        return httpx.Response(self.status, json={"ok": self.status < 400})


@pytest.fixture
def receiver():
    return Receiver()


def startClient(tmp_path, receiver, **clientOptions):
    transport = httpx.MockTransport(receiver.handler)

    def factory():
        engine = Engine(tmp_path, transport=transport)
        engine.store.settings.animation.autoHide = False  # most tests don't care about entrances
        engine.presence = "shown"
        return engine

    app.state.engineFactory = factory
    with TestClient(app, **clientOptions) as testClient:
        testClient.engine = app.state.engine
        testClient.token = app.state.engine.settings.access.apiToken
        testClient.authHeaders = {"Authorization": f"Bearer {testClient.token}"}
        yield testClient


@pytest.fixture
def client(tmp_path, receiver):
    # Default TestClient: peer "testclient", Host "testserver", so it behaves like another machine.
    yield from startClient(tmp_path, receiver)


@pytest.fixture
def localClient(tmp_path, receiver):
    # Peer 127.0.0.1 and Host 127.0.0.1:8777, so it behaves like the streamer's own PC.
    # Never request this and `client` in the same test: each one runs the app's lifespan
    # and replaces app.state.engine.
    yield from startClient(tmp_path, receiver, client=("127.0.0.1", 50000), base_url="http://127.0.0.1:8777")


@pytest.fixture
def twitchClientFactory(tmp_path):
    """Builds a TestClient that behaves like another machine (every call needs authHeaders), with fake Twitch behind it.

    Call it with `keepaliveS` for a fake that sends keepalives and with TwitchTimings overrides.
    The first call wins; the fixture stops the fake EventSub afterwards.
    """
    stack = ExitStack()

    def build(keepaliveS=None, **timings):
        eventSub, api, receiver = runInThread(keepaliveS), FakeTwitchApi(), Receiver()
        stack.callback(eventSub.stop)
        timings = {"pollIntervalS": 0.01, "backoffBaseS": 0.01, **timings}

        def factory():
            engine = Engine(tmp_path, transport=httpx.MockTransport(receiver.handler), twitchEndpoints=api.endpoints(eventSub.url, **timings))
            engine.store.settings.animation.autoHide = False
            engine.presence = "shown"
            return engine

        app.state.engineFactory = factory
        testClient = stack.enter_context(TestClient(app))
        testClient.engine = app.state.engine
        testClient.api = api
        testClient.eventSub = eventSub
        testClient.dataDir = tmp_path
        testClient.authHeaders = {"Authorization": f"Bearer {app.state.engine.settings.access.apiToken}"}
        return testClient

    with stack:
        yield build


@pytest.fixture
def twitchClient(twitchClientFactory):
    return twitchClientFactory()


# How long a real process may take to start. Only a ceiling: a start that works ends the wait at once. On 2026-12-21 the
# test PC needed over 20 seconds just to import the packages, and starts that worked were reported as failures.
startLimitS = 90.0


def waitForHealth(process, port, logPath, seconds=startLimitS):
    end = time.time() + seconds
    while time.time() < end:
        if process.poll() is not None:
            pytest.fail(f"server exited early with code {process.returncode}:\n{logPath.read_text(errors='replace')}")
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            connection.request("GET", "/api/health")
            ready = connection.getresponse().status == 200
            connection.close()
            if ready:
                return
        except OSError:
            time.sleep(0.1)
    pytest.fail(f"server did not answer /api/health within {seconds} seconds:\n{logPath.read_text(errors='replace')}")


@pytest.fixture
def startServer(tmp_path):
    """Returns start(dataDir, cwd=None, port=None, **env): runs `python -m plinkathon` and returns (process, port).

    Every process it started is terminated at teardown.
    """
    started = []

    def start(dataDir, cwd=None, port=None, **env):
        port = port or freePort()
        environment = {**os.environ, "PYTHONPATH": str(repoRoot), "PLINKATHON_HOST": "127.0.0.1", "PLINKATHON_PORT": str(port), "PLINKATHON_OPEN_BROWSER": "0", **env}
        environment.pop("PLINKATHON_DATA", None)
        if dataDir is not None:
            environment["PLINKATHON_DATA"] = str(dataDir)
        logPath = tmp_path / f"server{len(started)}.log"
        logFile = open(logPath, "wb")
        process = subprocess.Popen([sys.executable, "-m", "plinkathon"], cwd=str(cwd or tmp_path), env=environment, stdout=logFile, stderr=subprocess.STDOUT)
        started.append((process, logFile))
        waitForHealth(process, port, logPath)
        return process, port

    yield start
    for process, logFile in started:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        logFile.close()
