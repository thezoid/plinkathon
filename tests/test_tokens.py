# SPDX-License-Identifier: AGPL-3.0-or-later
"""The token file and the Twitch settings: safe at every edge."""

import json
import shutil
from pathlib import Path

import pytest
from faketwitch import sampleTokens

from plinkathon.config import Settings, SettingsStore
from plinkathon.tokens import TokenStore

fixturesDir = Path(__file__).parent / "fixtures"
secretAccess = "fake-access-sentinel"
secretRefresh = "fake-refresh-sentinel"


def sentinelTokens(clientId="fixtureclientid"):
    tokens = sampleTokens(clientId)
    tokens.accessToken, tokens.refreshToken = secretAccess, secretRefresh
    return tokens


def testSaveThenLoadReturnsTheSameTokens(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    store.save(sentinelTokens())
    assert store.load("fixtureclientid") == sentinelTokens()
    assert json.loads((tmp_path / "tokens.json").read_text(encoding="utf-8"))["version"] == 1
    assert list(tmp_path.glob("*.tmp")) == []


@pytest.mark.parametrize("otherId", ["anotherclientid", ""])
def testFileFromAnotherClientIdIsDeleted(tmp_path, otherId):
    store = TokenStore(tmp_path / "tokens.json")
    store.save(sentinelTokens())
    assert store.load(otherId) is None
    assert store.discarded is True
    assert not (tmp_path / "tokens.json").exists()


@pytest.mark.parametrize(
    "content",
    [
        '{"clientId": "fixtureclientid", "accessToken": "fake-access-sentinel"',  # cut off
        json.dumps({"clientId": "fixtureclientid", "accessToken": secretAccess}),  # keys missing
        json.dumps({**sentinelTokens().toJson(), "scopes": 5}),  # wrong type
        "[]",
    ],
)
def testCorruptFileIsDeletedWithAFixedLine(tmp_path, capsys, content):
    path = tmp_path / "tokens.json"
    path.write_text(content, encoding="utf-8")
    store = TokenStore(path)
    assert store.load("fixtureclientid") is None
    assert store.discarded is True and not path.exists()
    out = capsys.readouterr().out
    assert "tokens.json was unreadable and was removed" in out
    assert secretAccess not in out and "fixtureclientid" not in out


def testAnUnreadableFileIsKeptAndTheReadErrorIsRaised(tmp_path, capsys, monkeypatch):
    store = TokenStore(tmp_path / "tokens.json")
    store.save(sentinelTokens())

    def locked(self, *args, **kwargs):
        raise PermissionError("locked by another program")

    monkeypatch.setattr(Path, "read_text", locked)
    with pytest.raises(OSError):
        store.load("fixtureclientid")
    monkeypatch.undo()
    assert (tmp_path / "tokens.json").exists() and store.discarded is False
    out = capsys.readouterr().out
    assert "tokens.json could not be read" in out and secretAccess not in out
    assert store.load("fixtureclientid") == sentinelTokens()


def testMissingFileLoadsAsNothingAndClearIsSafe(tmp_path):
    store = TokenStore(tmp_path / "tokens.json")
    assert store.load("fixtureclientid") is None and store.discarded is False
    store.clear()
    store.clear()


def testReprAndStrHideBothTokens():
    tokens = sentinelTokens()
    for text in (repr(tokens), str(tokens), f"{tokens}", repr([tokens])):
        assert secretAccess not in text and secretRefresh not in text


def testOlderSettingsFileLoadsWithTwitchDefaults(tmp_path):
    target = tmp_path / "settings.json"
    shutil.copyfile(fixturesDir / "settings-phase3.json", target)
    twitch = SettingsStore(target).settings.twitch
    assert (twitch.clientId, twitch.extraBallOnTierUpgrade, twitch.extraBallOnPaidSwitch) == ("", False, False)
    assert not (tmp_path / "settings.broken.json").exists()


def testClientIdIsTrimmed():
    assert Settings.model_validate({"twitch": {"clientId": " abc123XYZ "}}).twitch.clientId == "abc123XYZ"


@pytest.mark.parametrize("bad", ["abc 123", "abc-123", "a" * 65])
def testBadClientIdIsRefusedOnSave(client, bad):
    resp = client.put("/api/settings", headers=client.authHeaders, json={"twitch": {"clientId": bad}})
    assert resp.status_code == 422
    assert client.engine.settings.twitch.clientId == ""


def testBadClientIdIsClearedOnLoadAndTheRestOfTheFileIsKept(tmp_path, capsys):
    target = tmp_path / "settings.json"
    stored = Settings().model_dump()
    stored["twitch"]["clientId"] = "not valid!"
    stored["events"]["secondsPerSub"] = 77
    target.write_text(json.dumps(stored), encoding="utf-8")
    loaded = SettingsStore(target).settings
    assert loaded.twitch.clientId == "" and loaded.events.secondsPerSub == 77
    assert not (tmp_path / "settings.broken.json").exists()
    assert "settings.json: clientId" in capsys.readouterr().out


def testSchemaShowsTheTwitchFieldsInOrder(client):
    schema = client.get("/api/settings/schema").json()
    props = schema["$defs"]["TwitchSettings"]["properties"]
    assert list(props) == ["clientId", "extraBallOnTierUpgrade", "extraBallOnPaidSwitch"]
    assert "widget" not in props["clientId"] and props["clientId"]["placeholder"] == "Paste your Twitch app's Client ID"
    assert props["clientId"]["title"] == "Client ID"
    for name in ("extraBallOnTierUpgrade", "extraBallOnPaidSwitch"):
        assert "within 10 minutes" in props[name]["description"]


def testExportKeepsTheClientId(client):
    draft = Settings().model_dump()
    draft["twitch"]["clientId"] = "abc123XYZ"
    resp = client.post("/api/settings/export", headers=client.authHeaders, json=draft)
    assert resp.status_code == 200 and resp.json()["twitch"]["clientId"] == "abc123XYZ"
