# SPDX-License-Identifier: AGPL-3.0-or-later
"""The three Twitch routes through the real app, with the fake Twitch HTTP API and a threaded fake EventSub.

TestClient runs the app's loop in its own thread, so the fake EventSub runs in a thread too
(fakeeventsub.runInThread). Nothing here reaches Twitch.
"""

import time

import httpx
import pytest
from conftest import Receiver
from fakeeventsub import runInThread
from faketwitch import FakeTwitchApi, approved, formOf, pending
from fastapi.testclient import TestClient

from plinkathon.app import app
from plinkathon.engine import Engine

connectPath = "/api/sources/twitch/connect"
statusPath = "/api/sources/twitch/status"


def waitUntil(condition, seconds: float = 2.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return bool(condition())


@pytest.fixture
def twitchClient(tmp_path):
    """A TestClient that behaves like another machine (every call needs authHeaders), with fake Twitch behind it."""
    eventSub, api, receiver = runInThread(), FakeTwitchApi(), Receiver()

    def factory():
        endpoints = api.endpoints(eventSub.url, pollIntervalS=0.01, backoffBaseS=0.01)
        engine = Engine(tmp_path, transport=httpx.MockTransport(receiver.handler), twitchEndpoints=endpoints)
        engine.store.settings.animation.autoHide = False
        engine.presence = "shown"
        return engine

    app.state.engineFactory = factory
    try:
        with TestClient(app) as testClient:
            testClient.engine = app.state.engine
            testClient.api = api
            testClient.eventSub = eventSub
            testClient.dataDir = tmp_path
            testClient.authHeaders = {"Authorization": f"Bearer {app.state.engine.settings.access.apiToken}"}
            yield testClient
    finally:
        eventSub.stop()


def saveClientId(client, clientId: str = "fixtureclientid") -> None:
    resp = client.put("/api/settings", headers=client.authHeaders, json={"twitch": {"clientId": clientId}})
    assert resp.status_code == 200


def statusOf(client) -> dict:
    return client.get(statusPath, headers=client.authHeaders).json()


def testConnectShowsCodeAndGoesLive(twitchClient):
    saveClientId(twitchClient)
    twitchClient.api.pollAnswers = [pending, approved]
    resp = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200
    assert set(resp.json()) == {"userCode", "verificationUri", "expiresIn"}
    assert "fake-device-sentinel" not in resp.text
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "connected")
    assert statusOf(twitchClient)["configured"] is True
    assert (twitchClient.dataDir / "tokens.json").exists()
    for route in ("device", "token"):
        sent = twitchClient.api.requestsTo(route)
        assert sent
        for request in sent:
            form = formOf(request)
            assert form["client_id"] == "fixtureclientid" and form["scopes"] == "channel:read:subscriptions"
            assert not any("secret" in key for key in form)
