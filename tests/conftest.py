# SPDX-License-Identifier: AGPL-3.0-or-later
import httpx
import pytest
from fastapi.testclient import TestClient

from plinkathon.app import app
from plinkathon.engine import Engine


class Receiver:
    """Fake downstream system (a subathon timer, Streamer.bot). Records every request."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.status = 200

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(self.status, json={"ok": self.status < 400})


@pytest.fixture
def receiver():
    return Receiver()


@pytest.fixture
def client(tmp_path, receiver):
    transport = httpx.MockTransport(receiver.handler)

    def factory():
        engine = Engine(tmp_path, transport=transport)
        engine.store.settings.animation.autoHide = False  # most tests don't care about entrances
        engine.presence = "shown"
        return engine

    app.state.engineFactory = factory
    with TestClient(app) as testClient:
        testClient.engine = app.state.engine
        testClient.token = app.state.engine.settings.access.apiToken
        testClient.authHeaders = {"Authorization": f"Bearer {testClient.token}"}
        yield testClient
