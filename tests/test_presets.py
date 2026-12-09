# SPDX-License-Identifier: AGPL-3.0-or-later
"""Output presets: each timer preset's exact request is pinned to a recorded request in tests/fixtures/presets."""

import json
import re
import time
import uuid
from pathlib import Path

import pytest

from plinkathon.config import OutputTarget, Settings
from plinkathon.outputs import buildRequest, parseHeaders
from plinkathon.presets import outputPresets
from plinkathon.templates import buildPayload, templateValues

fixturesDir = Path(__file__).parent / "fixtures" / "presets"
timerKeys = ["subathonManager", "mixItUp", "stagetimer"]
labels = ["Streamer.bot action", "Subathon Manager", "Mix It Up command", "Stagetimer (cloud, paid plan)", "Webhook (full JSON)", "Simple GET link", "Blank"]


def presetByKey(key):
    return next(preset for preset in outputPresets if preset["key"] == key)


def loadFixture(key):
    return json.loads((fixturesDir / f"{key}.json").read_text(encoding="utf-8"))


def sampleEntry(**over):
    entry = {
        "dropId": "fixture01", "user": "fixture_viewer", "type": "sub", "tier": "1", "count": 1, "slotIndex": 3, "label": "1x",
        "color": "#5BC0EB", "mode": "multiply", "slotValue": 1, "baseMs": 90_000, "resultMs": 90_000,
        "jackpot": False, "instant": False, "source": "api", "eventId": None, "ts": 1_800_000_000_000,
    }
    entry.update(over)
    return entry


def sampleValues(**over):
    return templateValues(buildPayload(sampleEntry(**over)))


def targetOf(key):
    return OutputTarget.model_validate(presetByKey(key)["target"])


def waitFor(predicate, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def saveOnlyOutput(client, key, **over):
    target = {**presetByKey(key)["target"], "retries": 0, **over}
    body = {"outputs": {"targets": [target]}, "board": {"enabled": False}, "events": {"secondsPerSub": 90}}
    assert client.put("/api/settings", headers=client.authHeaders, json=body).status_code == 200
    return target["name"]


def postSub(client, user="fixture_viewer"):
    assert client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": user}).status_code == 200


def firstResult(client):
    return client.get("/api/results", headers=client.authHeaders).json()[0]


def assertMatchesFixture(method, url, headers, body, fixture, skipId=False):
    want = fixture["request"]
    assert (method, url) == (want["method"], want["url"])
    for name, value in want["headers"].items():
        assert {k.lower(): v for k, v in headers.items()}[name.lower()] == value
    if "json" not in want:
        assert body == b""
        return
    got = json.loads(body)
    expected = dict(want["json"])
    if skipId:
        assert uuid.UUID(got.pop("id"))
        expected.pop("id")
    assert got == expected


# catalogue


def testPresetOrderAndLabels():
    assert [preset["key"] for preset in outputPresets] == ["streamerbot", "subathonManager", "mixItUp", "stagetimer", "webhook", "getUrl", "blank"]
    assert [preset["label"] for preset in outputPresets] == labels


def testNoPresetIsEverADefaultOutput():
    assert Settings().outputs.targets == []


def testMovedPresetsAreAsBefore():
    streamerBot = targetOf("streamerbot")
    assert (streamerBot.method, streamerBot.url, streamerBot.sign, streamerBot.fireOn, streamerBot.name) == ("POST", "http://127.0.0.1:7474/DoAction", False, "land", "Streamer.bot")
    body = json.loads(buildRequest(streamerBot, sampleValues(), "x")["body"])
    assert body["action"]["name"] == "Plinko Result" and body["args"]["resultSeconds"] == 90
    webhook = targetOf("webhook")
    assert (webhook.method, webhook.url, webhook.bodyTemplate, webhook.sign) == ("POST", "http://127.0.0.1:9000/plinkathon", "{json}", True)
    getLink = targetOf("getUrl")
    assert (getLink.method, getLink.url, getLink.sign) == ("GET", "http://127.0.0.1:8080/add?seconds={resultSeconds}&user={user}", False)
    assert presetByKey("blank")["target"] == {}
    for key in ("webhook", "getUrl"):
        assert "fireOn" not in presetByKey(key)["target"]


def testSchemaHandsOutPresetsWithoutAToken(client):
    resp = client.get("/api/settings/schema")
    assert resp.status_code == 200
    assert resp.json()["$defs"]["OutputSettings"]["properties"]["targets"]["presets"] == outputPresets
    assert Settings.model_json_schema()["$defs"]["OutputSettings"]["properties"]["targets"]["presets"] == outputPresets
    for secret in (client.token, client.engine.settings.outputs.signingSecret):
        assert secret not in resp.text


def testEveryPresetTargetIsAValidOutputTarget():
    for preset in outputPresets:
        assert set(preset["target"]) <= set(OutputTarget.model_fields), preset["key"]
        OutputTarget.model_validate(preset["target"])


# dropGuid


def testDropGuidIsStablePerDropAndDiffersBetweenDrops():
    first = sampleValues()["dropGuid"]
    assert sampleValues()["dropGuid"] == first
    assert sampleValues(dropId="fixture02")["dropGuid"] != first
    assert uuid.UUID(first).version == 5
    assert "dropGuid" not in buildPayload(sampleEntry())


def testDropGuidIsListedRightAfterDropId(client):
    names = [row["name"] for row in client.get("/api/templates/variables").json()]
    assert names[names.index("dropId") + 1] == "dropGuid"
    rows = {row["name"]: row["description"] for row in client.get("/api/templates/variables").json()}
    assert rows["dropGuid"] == "Unique id for this ball, as a GUID"


# contract: every timer preset against its recorded request


@pytest.mark.parametrize("key", timerKeys)
def testPresetBuildsItsRecordedRequest(key):
    request = buildRequest(targetOf(key), sampleValues(), "unused")
    assertMatchesFixture(request["method"], request["url"], request["headers"], request["body"], loadFixture(key))


@pytest.mark.parametrize("key", timerKeys)
def testPresetSendsItsRecordedRequestThroughTheApp(client, receiver, key):
    saveOnlyOutput(client, key)
    postSub(client)
    assert waitFor(lambda: receiver.requests)
    sent = receiver.requests[0]
    assertMatchesFixture(sent.method, str(sent.url), dict(sent.headers), sent.content, loadFixture(key), skipId=key == "subathonManager")
    if key == "subathonManager":
        assert json.loads(sent.content)["id"] == templateValues(buildPayload(sampleEntry(dropId=firstResult(client)["dropId"])))["dropGuid"]


# Subathon Manager


def testSubathonManagerSecondsIsANumberAndIdIsAGuid():
    body = json.loads(buildRequest(targetOf("subathonManager"), sampleValues(), "x")["body"])
    assert type(body["seconds"]) is int and body["seconds"] == 90
    assert body["amount"] == 1 and body["points"] == 1
    assert body["id"] == loadFixture("subathonManager")["request"]["json"]["id"]
    assert str(uuid.UUID(body["id"])) == body["id"]


def testResendCarriesTheSameGuidAndTwoTestsCarryTwo(client, receiver):
    receiver.status = 500
    saveOnlyOutput(client, "subathonManager")
    postSub(client)
    dropId = firstResult(client)["dropId"]
    assert waitFor(lambda: firstResult(client)["deliveries"].get("Subathon Manager"))
    receiver.status = 200
    assert client.post(f"/api/results/{dropId}/resend", headers=client.authHeaders).json()["resending"] == ["Subathon Manager"]
    assert waitFor(lambda: len(receiver.requests) == 2)
    ids = [json.loads(request.content)["id"] for request in receiver.requests]
    assert ids[0] == ids[1]
    receiver.requests.clear()
    for _ in range(2):
        assert client.post("/api/outputs/test", headers=client.authHeaders, json=presetByKey("subathonManager")["target"]).json()["ok"]
    first, second = (json.loads(request.content)["id"] for request in receiver.requests)
    assert first != second and uuid.UUID(first) and uuid.UUID(second)


# Mix It Up and Stagetimer


def testMixItUpBodyKeepsQuotesInANameParseable():
    request = buildRequest(targetOf("mixItUp"), sampleValues(user='Ann "the" Bear'), "x")
    body = json.loads(request["body"])
    assert body["Arguments"] == '90 Ann "the" Bear' and body["IgnoreRequirements"] is False and body["Platform"] == "Twitch"


def testStagetimerSendsNothingAboutTheViewer():
    request = buildRequest(targetOf("stagetimer"), sampleValues(user="private_viewer_name"), "x")
    assert request["url"].startswith("https://") and request["body"] == b""
    assert "private_viewer_name" not in repr(request)


def testStagetimerExportKeepsTheHeaderNameAndDropsTheKey(client):
    draft = {"outputs": {"targets": [presetByKey("stagetimer")["target"]]}}
    resp = client.post("/api/settings/export", headers=client.authHeaders, json=draft)
    assert resp.status_code == 200
    exported = resp.json()["outputs"]["targets"][0]
    assert exported["headers"] == "Authorization:" and exported["url"] == presetByKey("stagetimer")["target"]["url"]
    assert "PASTE_API_KEY" not in resp.text


def testNoPresetCarriesASecret():
    for preset in outputPresets:
        target = preset["target"]
        for value in parseHeaders(target.get("headers", "")).values():
            assert re.fullmatch(r"(Bearer )?PASTE_[A-Z_]+", value), preset["key"]
        assert "api_key" not in target.get("url", "")


# check info


@pytest.mark.parametrize("key", timerKeys)
def testTimerPresetsCarryCheckInfoThatMatchesTheirFixture(key):
    preset, fixture = presetByKey(key), loadFixture(key)
    check = preset["check"]
    assert set(check) == {"product", "version", "how", "checkedOn", "sourceUrl"}
    assert check["how"] in ("documentation and source", "documentation only")
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", check["checkedOn"]) and check["sourceUrl"].startswith("https://")
    assert (check["version"], check["how"], check["checkedOn"]) == (fixture["version"], fixture["how"], fixture["checkedOn"])
    assert fixture["preset"] == key and len(preset["help"]) == 2 and all(line.strip() for line in preset["help"])


def testOnlyTimerPresetsCarryCheckInfoAndHelp():
    for preset in outputPresets:
        assert ("check" in preset) == (preset["key"] in timerKeys) == ("help" in preset), preset["key"]


def testNoPresetTextHoldsAnEmDash():
    assert "\u2014" not in json.dumps(outputPresets, ensure_ascii=False)


# README entries (success criterion 3)

readmeText = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
readmeHeadings = {"subathonManager": "#### Subathon Manager", "mixItUp": "#### Mix It Up", "stagetimer": "#### Stagetimer"}


@pytest.mark.parametrize("key", timerKeys)
def testReadmeEntryStatesTheSameVersionDateAndNoReplayAsThePreset(key):
    check = presetByKey(key)["check"]
    start = readmeText.index(readmeHeadings[key])
    section = readmeText[start:readmeText.index("\n####", start + 5)]
    assert check["version"].removeprefix("Developer API ").removeprefix("API ") in section
    assert check["checkedOn"] in section
    assert re.search(r"[Nn]ot (yet )?replayed", section), "README must say the preset was not replayed"
