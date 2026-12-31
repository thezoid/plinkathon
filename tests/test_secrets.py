# SPDX-License-Identifier: AGPL-3.0-or-later
"""The schema hint decides what a secret is: defaults and exports follow it, with no second list."""

import json
import threading
from pathlib import Path

import pytest
from faketwitch import connected, connectPath, saveClientId, statusOf, statusPath, waitUntil
from pydantic import BaseModel, Field
from test_eventsub import subscribeEvent

import plinkathon.app as appModule
from plinkathon.config import Settings, SettingsStore, widget
from plinkathon.tokens import TokenSet
from plinkathon.twitch import TwitchSource
from plinkathon.twitchauth import DeviceStart

secretValues = ["fake-probe-secret", "fake-probe-listed", "fake-probe-optional", "fake-probe-mapped", "fake-probe-selfref"]


class ProbeItem(BaseModel):
    note: str = "plain item"
    token: str = Field("fake-probe-listed", json_schema_extra=widget("secret"))


class ProbeOptional(BaseModel):
    note: str = "plain optional"
    token: str = Field("fake-probe-optional", json_schema_extra=widget("secret"))


class ProbeMapped(BaseModel):
    note: str = "plain mapped"
    token: str = Field("fake-probe-mapped", json_schema_extra=widget("secret"))


class ProbeNode(BaseModel):
    note: str = "plain node"
    token: str = Field("fake-probe-selfref", json_schema_extra=widget("secret"))
    child: "ProbeNode | None" = None


class ProbeSection(BaseModel):
    secretText: str = Field("fake-probe-secret", json_schema_extra=widget("secret"))
    password: str = "plain password"
    items: list[ProbeItem] = Field(default_factory=lambda: [ProbeItem(), ProbeItem()])
    optionalPart: ProbeOptional | None = Field(default_factory=ProbeOptional)
    mapped: dict[str, ProbeMapped] = Field(default_factory=lambda: {"a": ProbeMapped()})
    tree: ProbeNode = Field(default_factory=lambda: ProbeNode(child=ProbeNode()))


class ProbeSettings(Settings):
    probe: ProbeSection = Field(default_factory=ProbeSection)


@pytest.fixture
def probeClient(client, monkeypatch):
    # Only the model is replaced. No other file knows about the probe field.
    monkeypatch.setattr(appModule, "Settings", ProbeSettings)
    return client


def exportOf(client, draft):
    resp = client.post("/api/settings/export", headers=client.authHeaders, json=draft)
    assert resp.status_code == 200, resp.text
    return resp.json()


def assertNoProbeSecrets(text):
    for value in secretValues:
        assert value not in text


def testAddedSecretFieldIsStrippedFromDefaultsAndExport(probeClient):
    defaults = probeClient.get("/api/settings/defaults")
    exported = exportOf(probeClient, ProbeSettings().model_dump())
    for body in (defaults.text, str(exported)):
        assertNoProbeSecrets(body)
    for probe in (defaults.json()["probe"], exported["probe"]):
        assert "secretText" not in probe
        assert probe["items"] == [{"note": "plain item"}, {"note": "plain item"}]
        assert probe["optionalPart"] == {"note": "plain optional"}
        assert probe["mapped"] == {"a": {"note": "plain mapped"}}
        assert probe["tree"] == {"note": "plain node", "child": {"note": "plain node", "child": None}}


def testPlainFieldSharingASecretNameStays(probeClient):
    # obs.password is a secret, probe.password is not: position in the schema decides, not the name
    exported = exportOf(probeClient, ProbeSettings().model_dump())
    assert "password" not in exported["obs"]
    assert exported["probe"]["password"] == "plain password"


def testRealSettingsExportHasNoSecrets(client):
    saved = client.get("/api/settings", headers=client.authHeaders).json()
    exported = exportOf(client, saved)
    assert "apiToken" not in exported["access"] and "signingSecret" not in exported["outputs"] and "password" not in exported["obs"]
    for value in (saved["access"]["apiToken"], saved["outputs"]["signingSecret"]):
        assert value not in str(exported)


def testHeaderNamesStayInOrderAndValuesGo(client):
    headers = "Authorization: Bearer abc\n\nno colon here\nX-Key:zz"
    targets = [
        {"name": "First", "url": "http://a.local/x?key=fake1", "headers": headers, "bodyTemplate": '{"k":"fake2"}'},
        {"name": "Second", "url": "http://b.local/y", "headers": "X-Second: fake3"},
    ]
    exported = exportOf(client, {"outputs": {"targets": targets}})["outputs"]["targets"]
    assert [t["name"] for t in exported] == ["First", "Second"]
    assert exported[0]["headers"] == "Authorization:\nX-Key:"
    assert exported[1]["headers"] == "X-Second:"
    assert exported[0]["url"] == "http://a.local/x?key=fake1" and exported[0]["bodyTemplate"] == '{"k":"fake2"}'
    assert "abc" not in str(exported) and "zz" not in str(exported) and "fake3" not in str(exported)


@pytest.mark.parametrize(
    "draft",
    [
        {},
        {"outputs": None},
        {"outputs": {}},
        {"outputs": {"targets": None}},
        {"outputs": {"targets": []}},
        {"outputs": {"targets": [{"name": "No headers"}]}},
        {"obs": None, "unknownSection": {"x": 1}},
    ],
)
def testPartialDraftsExportUnchanged(client, draft):
    assert exportOf(client, draft) == draft


def testABrokenSettingsFileIsNamedWithoutItsValues(tmp_path, capsys):
    stored = Settings().model_dump()
    stored["access"]["apiToken"] = {"nested": "fake-api-token"}
    stored["obs"]["password"] = ["fake-obs-password"]
    stored["outputs"]["targets"] = [{"name": "Timer", "headers": {"Authorization": "fake-header-key"}}]
    target = tmp_path / "settings.json"
    target.write_text(json.dumps(stored), encoding="utf-8")
    SettingsStore(target)
    line = capsys.readouterr().out
    assert "fake-" not in line
    for name in ("access.apiToken", "obs.password", "outputs.targets.0.headers", "settings.broken.json"):
        assert name in line
    assert json.loads((tmp_path / "settings.broken.json").read_text(encoding="utf-8")) == stored


def testAClearedValueIsNamedWithoutItsText(tmp_path, capsys):
    stored = Settings().model_dump()
    stored["twitch"]["clientId"] = "fake-token pasted in the wrong box"
    target = tmp_path / "settings.json"
    target.write_text(json.dumps(stored), encoding="utf-8")
    assert SettingsStore(target).settings.twitch.clientId == ""
    line = capsys.readouterr().out
    assert "clientId was cleared" in line and "fake-" not in line


def testASettingsFileThatIsNotJsonIsNamedWithoutItsText(tmp_path, capsys):
    target = tmp_path / "settings.json"
    target.write_text('{"access": {"apiToken": "fake-api-token", }', encoding="utf-8")
    SettingsStore(target)
    line = capsys.readouterr().out
    assert "fake-" not in line and "Invalid JSON" in line


def testExportNeedsAccess(client):
    assert client.post("/api/settings/export", json={}).status_code == 401


def testExportedFileImportsAndSavesWithoutTouchingSecrets(client, receiver):
    target = {"name": "Timer", "url": "http://timer.local/add?k=fake1", "headers": "Authorization: Bearer fake2", "bodyTemplate": "{json}"}
    saved = client.put("/api/settings", headers=client.authHeaders, json={"obs": {"password": "fake-obs-pass"}, "outputs": {"targets": [target]}}).json()
    exported = exportOf(client, saved)
    assert exported["outputs"]["targets"][0]["headers"] == "Authorization:"

    resp = client.put("/api/settings", headers=client.authHeaders, json=exported)
    assert resp.status_code == 200, resp.text
    after = client.get("/api/settings", headers=client.authHeaders).json()
    assert after["outputs"]["targets"][0]["headers"] == "Authorization:"
    for section, key in (("access", "apiToken"), ("outputs", "signingSecret"), ("obs", "password")):
        assert after[section][key] == saved[section][key]

    record = client.post("/api/outputs/test", headers=client.authHeaders, json=after["outputs"]["targets"][0]).json()
    assert record["ok"] is True
    assert receiver.requests[-1].headers.get("authorization") == ""


# Twitch: an exact-value sweep. The fake hands out known tokens and codes (api.issuedSecrets) and
# no channel the app has may carry one. The token file is the only place a token may live.

twitchStatusWords = ("off", "connecting", "connected", "needsLogin", "error")
twitchReadPaths = ("/api/settings", "/api/settings/defaults", "/api/public", "/api/results", "/api/stats", "/api/health", statusPath)


def twitchSecretValues(api) -> list[str]:
    """Every device code, token and user code the fake issued. The user code is allowed in the connect answer only."""
    return [*api.issuedSecrets, *api.issuedUserCodes]


def assertNoTwitchSecrets(text, secrets, channel="output"):
    for value in secrets:
        assert value not in text, f"a Twitch secret leaked into {channel}"


class WsTap:
    """Opens /ws as a dashboard and keeps every frame it receives, read on a thread because a read blocks."""

    def __init__(self, client):
        self.session = client.websocket_connect("/ws?role=dashboard")
        self.frames: list[str] = []

    def __enter__(self):
        self.socket = self.session.__enter__()
        self.reader = threading.Thread(target=self.readFrames, daemon=True)
        self.reader.start()
        return self

    def readFrames(self):
        try:
            while True:
                self.frames.append(self.socket.receive_text())
        except Exception:  # the socket closed: the tap is done
            return

    def __exit__(self, *exc):
        self.session.__exit__(*exc)
        self.reader.join(5)

    def types(self) -> list[str]:
        return [json.loads(frame)["type"] for frame in list(self.frames)]

    def twitchWords(self) -> list[str]:
        """The `twitch` word of every hello and status frame."""
        frames = [json.loads(frame) for frame in list(self.frames)]
        return [frame["status"]["twitch"] for frame in frames if frame["type"] in ("hello", "status")]


class TwitchSweep:
    """Gathers every channel the app talks through and checks it for the fake's secrets."""

    def __init__(self, client, tap, capfd):
        self.client, self.tap, self.capfd = client, tap, capfd
        self.consoleText = ""
        self.scanned: list[str] = []

    def dataFiles(self) -> str:
        """Every file in the data folder (settings.json, queue.json, results.jsonl) except the token file, which is meant to hold them."""
        files = [p for p in self.client.dataDir.iterdir() if p.is_file() and p.name != "tokens.json"]
        self.scanned = [p.name for p in files]
        return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in files)

    def channels(self) -> dict[str, str]:
        client, headers = self.client, self.client.authHeaders
        found = {path: client.get(path, headers=headers).text for path in twitchReadPaths}
        found["export"] = client.post("/api/settings/export", headers=headers, json=client.engine.settings.model_dump()).text
        found["ws"] = "\n".join(self.tap.frames)
        captured = self.capfd.readouterr()
        self.consoleText += captured.out + captured.err
        found["console"] = self.consoleText
        found["dataFiles"] = self.dataFiles()
        return found

    def assertClean(self) -> dict[str, str]:
        found, secrets = self.channels(), twitchSecretValues(self.client.api)
        assert self.client.api.issuedSecrets, "the fake issued nothing, so the sweep proved nothing"
        for channel, text in found.items():
            assertNoTwitchSecrets(text, secrets, channel)
        assert set(self.tap.twitchWords()) <= set(twitchStatusWords)
        return found


def testTwitchSecretsReachNoChannel(twitchClient, capfd):
    with WsTap(twitchClient) as tap:
        saveClientId(twitchClient)
        answer = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
        assert set(answer.json()) == {"userCode", "verificationUri", "expiresIn"}
        assert "fake-device-sentinel" not in answer.text
        assert waitUntil(lambda: statusOf(twitchClient)["status"] == "connected")
        twitchClient.eventSub.notify("channel.subscribe", subscribeEvent)
        assert waitUntil(lambda: "drop" in tap.types())
        TwitchSweep(twitchClient, tap, capfd).assertClean()
        assert "connected" in tap.twitchWords()
    assert set(twitchClient.api.issuedSecrets) == {"fake-device-sentinel", "fake-access-sentinel", "fake-refresh-sentinel"}


def landOneSub(client, tap):
    """A sub from the fake EventSub, dropped on the shortest fall the settings allow, so queue.json and results.jsonl exist."""
    assert client.put("/api/settings", headers=client.authHeaders, json={"board": {"dropDurationMs": 800}}).status_code == 200
    client.eventSub.notify("channel.subscribe", subscribeEvent)
    assert waitUntil(lambda: "landed" in tap.types(), seconds=5)


def testTwitchSecretsStayOutOfExportsAndResults(twitchClientFactory, capfd):
    client = twitchClientFactory(keepaliveS=0.05, watchdogS=0.3, validateIntervalS=0.2)
    with WsTap(client) as tap:
        connected(client)
        sweep = TwitchSweep(client, tap, capfd)
        client.api.validateAnswers, client.api.validations = [401, 200], 0  # the next hourly check finds the token stale
        assert waitUntil(lambda: client.api.refreshCount == 1 and statusOf(client)["status"] == "connected")
        assert {"fake-access-1", "fake-refresh-1"} <= set(client.api.issuedSecrets)
        landOneSub(client, tap)
        sweep.assertClean()
        client.eventSub.silence()  # a silent drop, then the gap
        assert waitUntil(lambda: client.eventSub.fake.connections == 2 and "gap" in statusOf(client))
        assert set(statusOf(client)["gap"]) == {"start", "end"}
        sweep.assertClean()
        assert client.post("/api/sources/twitch/disconnect", headers=client.authHeaders).status_code == 200
        assert waitUntil(lambda: statusOf(client)["status"] == "off" and "off" in tap.twitchWords()[-1:])
        sweep.assertClean()
    assert not (client.dataDir / "tokens.json").exists()
    assert {"settings.json", "results.jsonl"} <= set(sweep.scanned)


def testTwitchObjectsHideSecretsInRepr():
    sentinels = ["fake-repr-access", "fake-repr-refresh", "fake-repr-device", "FAKEREPR"]
    tokens = TokenSet("clientid", "1", "login", sentinels[0], sentinels[1], ["channel:read:subscriptions"], 1, 2)
    device = DeviceStart(sentinels[2], sentinels[3], "https://twitch.test/activate?device-code=FAKEREPR", 1800, 5)
    source = TwitchSource(Path("."), lambda: Settings(), lambda event: "ok", lambda word: None)
    source.tokens = tokens
    for thing in (tokens, device, source, source.tokens):
        assertNoTwitchSecrets(repr(thing), sentinels, type(thing).__name__)
        assertNoTwitchSecrets(str(thing), sentinels, type(thing).__name__)
