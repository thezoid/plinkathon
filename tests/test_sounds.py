# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hostile names and files, serving and listing for data/sounds."""

import json
import re
import shutil
import wave
from pathlib import Path

import pytest

from plinkathon.config import OutputTarget, Settings
from plinkathon.engine import Engine
from plinkathon.filenames import deviceNames, fileNameProblem, maxNameLength, plainName
from plinkathon.sounds import maxClipSeconds, maxListed, maxSoundBytes, oggSeconds

soundExtensions = (".wav", ".ogg")


def writeWav(path, seconds=0.1, rate=8000):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"\x00\x00" * int(rate * seconds))
    return path


def testEngineCreatesEmptySoundsFolder(tmp_path):
    Engine(tmp_path)
    assert (tmp_path / "sounds").is_dir()
    assert list((tmp_path / "sounds").iterdir()) == []


def testFileNameRuleAcceptsPlainNames():
    for name in ("tick.wav", "Tick.WAV", "my sound-2.ogg", "a" * 60 + ".wav"):
        assert fileNameProblem(name, soundExtensions) is None, name


def testFileNameRuleRefusesNonPlainNames():
    names = ["../x.wav", "a/b.wav", "a\\b.wav", ".hidden.wav", "a:b.wav", "tick.wav.", "tick.wav ", "tick\x00.wav", "tick\n.wav", "tick.mp3", "NUL"]
    for name in names:
        assert fileNameProblem(name, soundExtensions) == "plain", repr(name)


def testFileNameRuleRefusesDeviceNames():
    for name in ("NUL.wav", "nul .wav", "con.ogg", "COM1.wav", "LPT9.wav", "AUX.tar.wav"):
        assert fileNameProblem(name, soundExtensions) == "reserved", name


def testFileNameRuleRefusesLongNames():
    assert fileNameProblem("a" * 61 + ".wav", soundExtensions) == "long"
    assert fileNameProblem("a" * 60 + ".wav", soundExtensions) is None


def testServesWavWithoutTokenAndFixedHeaders(client):
    path = writeWav(client.engine.soundsDir / "tick.wav")
    for name in ("tick.wav", "TICK.WAV"):
        response = client.get(f"/sounds/{name}")
        assert response.status_code == 200, name
        assert response.headers["content-type"].startswith("audio/wav")
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["cache-control"] == "no-cache"
        assert response.headers["cross-origin-resource-policy"] == "same-origin"
        assert response.content == path.read_bytes()


def testHostileSoundNamesGet404(client):
    writeWav(client.engine.soundsDir / "tick.wav")
    (client.engine.root / "settings.json").write_text("{}")
    for name in ("missing.wav", "..%5Csettings.json", "tick%00.wav", ".tick.wav", "..%2Fsettings.json", "tick.mp3"):
        assert client.get(f"/sounds/{name}").status_code == 404, name


def testThemesUseSharedNameRule(client):
    assert client.get("/themes/neon.css").status_code == 200
    assert client.get("/themes/NUL.css").status_code == 404


def writeBytes(path, data):
    path.write_bytes(data)
    return path


def wavHeader(dataSize, rate=8000, byteRate=None):
    byteRate = rate * 2 if byteRate is None else byteRate
    fmt = b"fmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") + (1).to_bytes(2, "little")
    fmt += rate.to_bytes(4, "little") + byteRate.to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
    return b"RIFF" + ((36 + dataSize) & 0xFFFFFFFF).to_bytes(4, "little") + b"WAVE" + fmt + b"data" + dataSize.to_bytes(4, "little")


def listing(client):
    response = client.get("/api/sounds", headers=client.authHeaders)
    assert response.status_code == 200
    return response.json()


def statuses(client):
    return {f["name"]: f["status"] for f in listing(client)["files"]}


def testTooBigFileIsListedAndRefused(client):
    path = client.engine.soundsDir / "big.wav"
    writeBytes(path, wavHeader(10) + b"\x00" * (maxSoundBytes + 1))
    assert statuses(client) == {"big.wav": "tooBig"}
    assert client.get("/sounds/big.wav").status_code == 404


def testNotAudioFilesAreListedAndRefused(client):
    writeBytes(client.engine.soundsDir / "text.wav", b"this is plain text, not audio")
    writeBytes(client.engine.soundsDir / "empty.ogg", b"")
    assert statuses(client) == {"empty.ogg": "notAudio", "text.wav": "notAudio"}
    assert client.get("/sounds/text.wav").status_code == 404
    assert client.get("/sounds/empty.ogg").status_code == 404


def testClipLengthLimitUsesHeaderDuration(client):
    writeWav(client.engine.soundsDir / "long.wav", seconds=20)
    writeWav(client.engine.soundsDir / "edge.wav", seconds=15)
    assert statuses(client) == {"edge.wav": "ok", "long.wav": "tooLong"}
    assert client.get("/sounds/long.wav").status_code == 404
    assert client.get("/sounds/edge.wav").status_code == 200


def testStreamingWavSizeComesFromFileSize(client):
    writeBytes(client.engine.soundsDir / "live.wav", wavHeader(0xFFFFFFFF) + b"\x00" * 1600)
    assert statuses(client) == {"live.wav": "ok"}


def testZeroByteRateWavIsNotAudio(client):
    writeBytes(client.engine.soundsDir / "zero.wav", wavHeader(100, byteRate=0) + b"\x00" * 100)
    assert statuses(client) == {"zero.wav": "notAudio"}


def testWavWithLargeMetadataChunkBeforeDataIsOk(client):
    source = writeWav(client.engine.soundsDir / "plain.wav").read_bytes()
    riffAndFmt, audio = source[:36], source[36:]
    padding = b"LIST" + (6000).to_bytes(4, "little") + b"\x00" * 6000
    body = riffAndFmt[8:] + padding + audio
    writeBytes(client.engine.soundsDir / "padded.wav", b"RIFF" + len(body).to_bytes(4, "little") + body)
    assert statuses(client) == {"padded.wav": "ok", "plain.wav": "ok"}
    assert client.get("/sounds/padded.wav").status_code == 200
    writeBytes(client.engine.soundsDir / "nodata.wav", b"RIFF" + (4).to_bytes(4, "little") + b"WAVE")
    assert statuses(client)["nodata.wav"] == "notAudio"


def testUnreadableFolderOrVanishedFileIsNotA500(client, monkeypatch):
    writeWav(client.engine.soundsDir / "tick.wav")

    class FakeEntry:
        def __init__(self, name, folder):
            self.name, self.path = name, str(folder / name)

        def is_file(self, follow_symlinks=True):
            return True

        def stat(self, follow_symlinks=True):
            raise FileNotFoundError(self.name)

    class FakeScan:
        def __init__(self, entries):
            self.entries = entries

        def __enter__(self):
            return iter(self.entries)

        def __exit__(self, *exc):
            return False

    folder = client.engine.soundsDir
    monkeypatch.setattr("plinkathon.sounds.os.scandir", lambda _: FakeScan([FakeEntry("gone.wav", folder)]))
    assert listing(client)["files"] == []
    assert client.get("/sounds/gone.wav").status_code == 404

    def refuse(_):
        raise PermissionError("denied")

    monkeypatch.setattr("plinkathon.sounds.os.scandir", refuse)
    assert listing(client)["files"] == []
    assert client.get("/sounds/tick.wav").status_code == 404


def testNameThatIsNotValidTextIsSkippedNotA500(client, monkeypatch):
    folder = client.engine.soundsDir
    writeWav(folder / "tick.wav")

    class FakeEntry:
        def __init__(self, name):
            self.name, self.path = name, str(folder / name)

        def is_file(self, follow_symlinks=True):
            return True

        def stat(self, follow_symlinks=True):
            return (folder / "tick.wav").stat()

    class FakeScan:
        def __enter__(self):
            return iter([FakeEntry("\udc80.wav"), FakeEntry("tick.wav")])

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr("plinkathon.sounds.os.scandir", lambda _: FakeScan())
    assert [f["name"] for f in listing(client)["files"]] == ["tick.wav"]


def testListingNeedsTokenAndCarriesLimits(client):
    writeWav(client.engine.soundsDir / "tick.wav")
    assert client.get("/api/sounds").status_code == 401
    body = listing(client)
    assert body["isTruncated"] is False
    assert body["limits"] == {"maxBytes": maxSoundBytes, "maxFiles": maxListed, "maxSeconds": maxClipSeconds}
    assert body["files"][0]["name"] == "tick.wav" and body["files"][0]["size"] > 44


def testListingIsSortedAndOnlyShowsSoundFiles(client):
    for name in ("b.wav", "A.wav", "c.wav"):
        writeWav(client.engine.soundsDir / name)
    writeBytes(client.engine.soundsDir / "notes.txt", b"hi")
    writeBytes(client.engine.soundsDir / "tick.mp3", b"hi")
    assert [f["name"] for f in listing(client)["files"]] == ["A.wav", "b.wav", "c.wav"]


def testListingCutsOffAtSixtyFiles(client):
    for i in range(maxListed + 1):
        writeWav(client.engine.soundsDir / f"s{i:02d}.wav", seconds=0.01)
    body = listing(client)
    assert len(body["files"]) == maxListed and body["isTruncated"] is True


def testFilesPastTheListingCutOffAreNotServed(client):
    for i in range(maxListed + 1):
        writeWav(client.engine.soundsDir / f"s{i:02d}.wav", seconds=0.01)
    assert client.get(f"/sounds/s{maxListed - 1:02d}.wav").status_code == 200
    assert client.get(f"/sounds/s{maxListed:02d}.wav").status_code == 404


def testListingHoldsNoFolderPath(client):
    writeWav(client.engine.soundsDir / "tick.wav")
    response = client.get("/api/sounds", headers=client.authHeaders)
    assert str(client.engine.root) not in response.text and "folder" not in response.json()


fixtures = Path(__file__).parent / "fixtures"


def withLastGranule(data, seconds):
    """Overwrite the last Ogg page's granule position (the server never checks CRCs)."""
    last = data.rfind(b"OggS")
    rate = int.from_bytes(data[40:44], "little")
    return data[: last + 6] + (seconds * rate).to_bytes(8, "little") + data[last + 14 :]


def testOggFilesAreOkAndServed(client):
    for name in ("beep.ogg", "beepOpus.ogg"):
        shutil.copy(fixtures / name, client.engine.soundsDir / name)
    assert statuses(client) == {"beep.ogg": "ok", "beepOpus.ogg": "ok"}
    for name in ("beep.ogg", "beepOpus.ogg"):
        response = client.get(f"/sounds/{name}")
        assert response.status_code == 200 and response.headers["content-type"].startswith("audio/ogg")
        data = (fixtures / name).read_bytes()
        assert oggSeconds(data[:4096], data[-65536:]) == pytest.approx(0.3, abs=0.05)


def testLongOggIsTooLong(client):
    data = (fixtures / "beep.ogg").read_bytes()
    writeBytes(client.engine.soundsDir / "long.ogg", withLastGranule(data, 20))
    assert statuses(client) == {"long.ogg": "tooLong"}
    assert client.get("/sounds/long.ogg").status_code == 404


@pytest.mark.parametrize("name", ["NUL.wav", "nul .wav", "con.ogg", "COM1.wav", "AUX.tar.wav"])
def testDeviceNamedFilesAreBadNames(client, name):
    try:
        writeWav(client.engine.soundsDir / name)
    except OSError as err:
        pytest.skip(f"this OS refuses to create {name}: {err}")
    assert statuses(client) == {name: "badName"}
    assert client.get(f"/sounds/{name}").status_code == 404


def testSymlinkIsNeitherListedNorServed(client):
    target = writeWav(client.engine.soundsDir / "real.wav")
    try:
        (client.engine.soundsDir / "link.wav").symlink_to(target)
    except OSError as err:
        pytest.skip(f"this OS refuses to create symlinks: {err}")
    assert statuses(client) == {"real.wav": "ok"}
    assert client.get("/sounds/link.wav").status_code == 404


def testExactCaseWinsOnCaseSensitiveFolder(client):
    folder = client.engine.soundsDir
    upper = writeWav(folder / "Tick.wav", seconds=0.1)
    if not (folder / "tick.wav").exists():
        lower = writeWav(folder / "tick.wav", seconds=0.2)
    else:
        pytest.skip("this folder is case-insensitive, so Tick.wav and tick.wav are one file")
    assert client.get("/sounds/tick.wav").content == lower.read_bytes()
    assert client.get("/sounds/Tick.wav").content == upper.read_bytes()


# settings fields


def putOverlay(client, patch):
    return client.put("/api/settings", json={"overlay": patch}, headers=client.authHeaders)


def messageOf(response):
    return response.json()["detail"][0]["msg"]


def testSoundSettingReachesOverlaysThroughPublicConfig(client):
    assert putOverlay(client, {"tickSound": "tick.wav"}).status_code == 200
    assert client.get("/api/public").json()["config"]["overlay"]["tickSound"] == "tick.wav"


def testSoundNameNotInFolderIsAcceptedAndTrimmed(client):
    assert putOverlay(client, {"landSound": "missing.wav"}).status_code == 200
    response = putOverlay(client, {"jackpotSound": " tick.wav "})
    assert response.status_code == 200
    assert response.json()["overlay"]["jackpotSound"] == "tick.wav"


@pytest.mark.parametrize(
    "name, message",
    [
        ("NUL.wav", "Windows reserves that name, so rename the file, like tick.wav"),
        ("../x.wav", "use a plain file name ending in .wav or .ogg, like tick.wav"),
        ("tick.mp3", "use a plain file name ending in .wav or .ogg, like tick.wav"),
        ("a" * 65 + ".wav", "keep the file name to 64 characters or fewer"),
    ],
)
def testBadSoundNameIsRefusedWithAPlainSentence(client, name, message):
    response = putOverlay(client, {"tickSound": name})
    assert response.status_code == 422
    assert messageOf(response) == message
    assert not messageOf(response).startswith("Value error")


def putSlots(client, slotPatch):
    slots = client.get("/api/settings", headers=client.authHeaders).json()["board"]["slots"]
    slots[0].update(slotPatch)
    return client.put("/api/settings", json={"board": {"slots": slots}}, headers=client.authHeaders)


def testSlotEffectsAreSavedAndSentToOverlays(client):
    response = putSlots(client, {"landSound": "boom.wav", "confetti": "on", "floaterColor": "#FF5D8F"})
    assert response.status_code == 200
    first = client.get("/api/public").json()["config"]["slots"][0]
    assert (first["landSound"], first["confetti"], first["floaterColor"]) == ("boom.wav", "on", "#FF5D8F")


def testSlotLandSoundIsRefusedWithPathToTheField(client):
    response = putSlots(client, {"landSound": "a/b.wav"})
    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["loc"][:4] == ["board", "slots", 0, "landSound"]
    assert detail["msg"] == "use a plain file name ending in .wav or .ogg, like tick.wav"


# loading settings.json from disk

fixturesDir = Path(__file__).parent / "fixtures"


def writeSettings(folder, patchFn):
    document = json.loads((fixturesDir / "settings-0.2.0.json").read_text(encoding="utf-8"))
    patchFn(document)
    (folder / "settings.json").write_text(json.dumps(document), encoding="utf-8")
    return document


def hurtSettings(document):
    document["overlay"]["tickSound"] = "NUL.wav"
    document["overlay"]["themeFile"] = "NUL.css"
    document["board"]["slots"][0]["landSound"] = "../x.wav"
    document["board"]["slots"][1]["floaterColor"] = "url(x)"


def testBadValuesOnDiskAreClearedAndNothingElseIsLost(tmp_path, capsys):
    original = writeSettings(tmp_path, hurtSettings)
    settings = Engine(tmp_path).settings
    assert settings.overlay.tickSound == "" and settings.overlay.themeFile == ""
    assert settings.board.slots[0].landSound == "" and settings.board.slots[1].floaterColor == ""
    assert settings.access.apiToken == original["access"]["apiToken"]
    assert settings.overlay.soundVolume == 25 and settings.board.slots[2].label == "10x"
    assert not (tmp_path / "settings.broken.json").exists()
    printed = capsys.readouterr().out
    for field in ("tickSound", "themeFile", "landSound", "floaterColor"):
        assert printed.count(f"settings.json: {field} ") == 1, field


def testSameBadValuesAreRefusedOnSave(client):
    assert putOverlay(client, {"tickSound": "NUL.wav"}).status_code == 422
    assert putOverlay(client, {"themeFile": "NUL.css"}).status_code == 422
    assert putSlots(client, {"landSound": "../x.wav"}).status_code == 422
    assert putSlots(client, {"floaterColor": "url(x)"}).status_code == 422


def sameWhereWritten(old, new, where=""):
    if isinstance(old, dict):
        for key, value in old.items():
            assert key in new, f"{where}/{key} is missing"
            sameWhereWritten(value, new[key], f"{where}/{key}")
    elif isinstance(old, list):
        assert len(old) == len(new), where
        for index, value in enumerate(old):
            sameWhereWritten(value, new[index], f"{where}/{index}")
    else:
        assert old == new, f"{where}: {old!r} became {new!r}"


def testSettingsFrom020LoadUnchanged(tmp_path):
    target = tmp_path / "settings.json"
    shutil.copyfile(fixturesDir / "settings-0.2.0.json", target)
    before = target.read_bytes()
    fixture = json.loads(before)
    settings = Engine(tmp_path).settings
    assert not (tmp_path / "settings.broken.json").exists()
    sameWhereWritten(fixture, settings.model_dump())
    assert settings.access.apiToken == "fake-api-token-020"
    look = settings.overlay
    assert (look.tickSound, look.landSound, look.jackpotSound) == ("", "", "")
    assert (look.tickVolume, look.landVolume, look.jackpotVolume) == (100, 100, 100)
    assert all((s.landSound, s.confetti, s.floaterColor) == ("", "auto", "") for s in settings.board.slots)
    assert target.read_bytes() == before


@pytest.mark.parametrize("name", ["settings-0.2.0.json", "settings-phase3.json"])
def testOldSettingsKeepValuesAndTakeNewDefaults(tmp_path, name):
    """Generic on purpose: a field a later phase adds to animation or text needs no edit here."""
    target = tmp_path / "settings.json"
    shutil.copyfile(fixturesDir / name, target)
    before = target.read_bytes()
    fixture = json.loads(before)
    settings = Engine(tmp_path).settings
    assert not (tmp_path / "settings.broken.json").exists()
    sameWhereWritten(fixture, settings.model_dump())
    defaults = Settings().model_dump()
    loaded = settings.model_dump()
    for section in ("animation", "text"):
        for key in defaults[section]:
            if key not in fixture[section]:
                assert loaded[section][key] == defaults[section][key], f"{section}.{key}"
    outputDefaults = OutputTarget().model_dump()
    for written, kept in zip(fixture["outputs"]["targets"], loaded["outputs"]["targets"]):
        for key in outputDefaults:
            expected = written[key] if key in written else outputDefaults[key]
            assert kept[key] == expected, f"outputs.targets.{key}"
    assert target.read_bytes() == before


@pytest.mark.parametrize("name", ["NUL.css", "con.css"])
def testReservedThemeNamesAreRefused(client, name):
    response = putOverlay(client, {"themeFile": name})
    assert response.status_code == 422
    assert messageOf(response) == "Windows reserves that name, so rename the file, like neon.css"


@pytest.mark.parametrize("name", ["../x.css", "a/b.css", "x.js"])
def testNonPlainThemeNamesAreRefused(client, name):
    response = putOverlay(client, {"themeFile": name})
    assert response.status_code == 422
    assert messageOf(response) == "use a plain file name ending in .css, like neon.css"


@pytest.mark.parametrize("name", ["neon.css", "Neon.CSS"])
def testPlainThemeNamesAreAccepted(client, name):
    assert putOverlay(client, {"themeFile": name}).status_code == 200


def testOverlayClipLimitMatchesServer():
    """sound.js decodes clips up to the same length the server lists as ok."""
    script = Path(__file__).resolve().parent.parent / "plinkathon" / "static" / "sound.js"
    found = re.search(r"maxClipSeconds:\s*(\d+)", script.read_text(encoding="utf-8"))
    assert found, "sound.js has no maxClipSeconds"
    assert int(found.group(1)) == maxClipSeconds


def testDashboardNameRuleMirrorsServer():
    """soundfield.js hand-copies the name rule, so a change to filenames.py must change it too."""
    script = Path(__file__).resolve().parent.parent / "plinkathon" / "static" / "soundfield.js"
    text = script.read_text(encoding="utf-8")
    assert int(re.search(r"soundNameMax\s*=\s*(\d+)", text).group(1)) == maxNameLength
    assert plainName.pattern in text
    line = re.search(r"soundDeviceNames\s*=\s*new Set\((.*)\);", text).group(1)
    names = set(re.findall(r'"([A-Z]+)"', line))
    for count, prefix in re.findall(r"\{ length: (\d+) \}, \(_, i\) => `([A-Z]+)\$\{i \+ 1\}`", line):
        names |= {f"{prefix}{i}" for i in range(1, int(count) + 1)}
    assert names == deviceNames


@pytest.mark.parametrize("field", ["tickVolume", "landVolume", "jackpotVolume"])
@pytest.mark.parametrize("value, accepted", [(0, True), (100, True), (-1, False), (101, False)])
def testEachSoundVolumeKeepsToZeroToOneHundred(client, field, value, accepted):
    assert (putOverlay(client, {field: value}).status_code == 200) is accepted


def testSlotConfettiOnlyTakesAutoOnOrOff(client):
    for choice in ("auto", "on", "off"):
        assert putSlots(client, {"confetti": choice}).status_code == 200
    assert putSlots(client, {"confetti": "sometimes"}).status_code == 422
