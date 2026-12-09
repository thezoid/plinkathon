# SPDX-License-Identifier: AGPL-3.0-or-later
"""The schema hint decides what a secret is: defaults and exports follow it, with no second list."""

import pytest
from pydantic import BaseModel, Field

import plinkathon.app as appModule
from plinkathon.config import Settings, widget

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
