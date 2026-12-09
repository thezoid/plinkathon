# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hostile names and files, serving and listing for data/sounds."""

import wave

import pytest

from plinkathon.engine import Engine
from plinkathon.filenames import fileNameProblem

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
