# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trust this PC means this PC: the rule that lets a request skip the token."""

import http.client

import pytest
from conftest import freePort, startClient

import plinkathon.app
from plinkathon.__main__ import main


def testRealServerJudgesEachRequest(startServer, tmp_path):
    # A real process with FORWARDED_ALLOW_IPS=* set. This checks that each request on a kept-open connection is
    # judged on its own. The proxy_headers=False setting itself is guarded by testMainHandsUvicornTheAppWithProxyHeadersOff,
    # because isLocal refuses any X-Forwarded-* header, so no loopback probe can tell proxy headers on from off.
    process, port = startServer(tmp_path / "data", FORWARDED_ALLOW_IPS="*")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)

    def status(method, path, headers=None):
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        response.read()
        return response.status

    # One kept-open connection: each request is judged on its own.
    assert status("GET", "/api/settings") == 200
    assert status("GET", "/api/settings", {"Host": "other.example"}) == 401
    assert status("GET", "/api/settings", {"X-Forwarded-For": "127.0.0.1"}) == 401
    assert status("POST", "/api/widget/peek?seconds=1", {"Origin": "null"}) == 401
    assert status("GET", "/api/settings") == 200
    connection.close()


@pytest.mark.parametrize("host", ["127.0.0.1:8777", "LOCALHOST:8777", "[::1]:8777"])
def testPlainLocalHostFormsNeedNoToken(localClient, host):
    assert localClient.get("/api/settings", headers={"Host": host}).status_code == 200


def testNormalLocalWritesNeedNoToken(localClient):
    # Streamer.bot style: a JSON POST from this PC, and a dashboard write from its own page.
    assert localClient.post("/api/events", json={"type": "sub"}).status_code == 200
    sameOrigin = {"Origin": "http://127.0.0.1:8777"}
    assert localClient.post("/api/events", headers=sameOrigin, json={"type": "sub"}).status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "other.example"},
        {"Host": "127.0.0.1.other.example"},
        {"Host": "127.0.0.1@other.example"},
        {"Host": "localhost."},
        {"X-Forwarded-For": "203.0.113.9"},
        {"X-Forwarded-For": "127.0.0.1"},
        {"X-Forwarded-Host": "127.0.0.1"},
        {"Forwarded": "for=203.0.113.9"},
        {"Via": "1.1 proxy.example"},
        {"X-Real-IP": "203.0.113.9"},
        {"CF-Connecting-IP": "203.0.113.9"},
        {"Origin": "null"},
    ],
    ids=lambda headers: "-".join(f"{name}={value}" for name, value in headers.items()),
)
def testOneChangedThingNeedsTheToken(localClient, headers):
    assert localClient.get("/api/settings", headers=headers).status_code == 401
    assert localClient.get("/api/settings", headers={**headers, **localClient.authHeaders}).status_code == 200


def testForeignOriginIsStillRefused(localClient):
    assert localClient.get("/api/settings", headers={"Origin": "http://other.example"}).status_code == 403


def testTurnedOffNeedsTheTokenEvenLocally(localClient):
    body = {"access": {"allowLocalWithoutToken": False}}
    assert localClient.put("/api/settings", headers=localClient.authHeaders, json=body).status_code == 200
    assert localClient.get("/api/settings").status_code == 401


def testMainHandsUvicornTheAppWithProxyHeadersOff(monkeypatch, tmp_path):
    port = freePort()
    monkeypatch.setenv("PLINKATHON_DATA", str(tmp_path))
    monkeypatch.setenv("PLINKATHON_PORT", str(port))
    monkeypatch.setenv("PLINKATHON_OPEN_BROWSER", "0")
    calls = []

    def fakeRun(self, sockets=None):
        calls.append((self.config, [held.getsockname()[1] for held in sockets]))
        self.started = True  # a run that never started would exit with uvicorn's failure code

    monkeypatch.setattr("uvicorn.Server.run", fakeRun)
    main()
    (config, heldPorts), = calls
    assert config.app is plinkathon.app.app
    assert config.proxy_headers is False
    assert heldPorts == [port]  # the port is held from the check into uvicorn


def testRepeatedHostHeaderNeedsTheToken(localClient):
    twoHosts = [("Host", "127.0.0.1:8777"), ("Host", "other.example")]
    assert localClient.get("/api/settings", headers=twoHosts).status_code == 401
    assert localClient.get("/api/settings", headers=[*twoHosts, *localClient.authHeaders.items()]).status_code == 200


def testAnyXForwardedHeaderNeedsTheTokenEvenIfNotListed(localClient):
    headers = {"X-Forwarded-Proto": "https"}
    assert localClient.get("/api/settings", headers=headers).status_code == 401


@pytest.fixture
def lanClient(tmp_path, receiver):
    # A correct local Host header, but the peer is another machine on the network.
    yield from startClient(tmp_path, receiver, client=("192.168.1.50", 50000), base_url="http://127.0.0.1:8777")


def testLanPeerWithALocalHostHeaderNeedsTheToken(lanClient):
    assert lanClient.get("/api/settings").status_code == 401
    assert lanClient.get("/api/settings", headers=lanClient.authHeaders).status_code == 200


def testHostHeaderGivenAsAListStillCountsAsLocalWhenSingle(localClient):
    # Guards the repeated-Host test above: the list form itself must not be what trips the rule.
    assert localClient.get("/api/settings", headers=[("Host", "127.0.0.1:8777")]).status_code == 200
