# SPDX-License-Identifier: AGPL-3.0-or-later
"""Custom keyframes: the validator, the save refusals and how a settings file on disk is read."""

import json
from typing import get_args

import pytest

from plinkathon import config, keyframes
from plinkathon.keyframes import problem

enterExample = '[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]'
exitExample = '[{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.6)"}]'
scaleKey = '[{"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1}]'
scaleMessage = "Entrance keyframes, frame 1: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2)."


def frames(*items):
    return json.dumps(list(items))


def twoFrames(first, second=None):
    return frames(first, second or {"opacity": 1})


# the validator on its own


def testEmptyTextIsNotAProblem():
    assert problem("", "enter") is None
    assert problem("   ", "exit") is None


def testThePlaceholdersPass():
    assert problem(enterExample, "enter") is None
    assert problem(exitExample, "exit") is None


def testSeparateScaleIsNamedWithTheFrame():
    assert problem(scaleKey, "enter") == scaleMessage


@pytest.mark.parametrize("key, example", [("translate", "translate(0px, 40px)"), ("rotate", "rotate(10deg)")])
def testOtherSeparateTransformsNameTheirExample(key, example):
    text = twoFrames({"opacity": 0}, {"opacity": 1, key: "1"})
    assert problem(text, "enter").endswith(f"Put it inside transform, like transform: {example}.")
    assert problem(text, "exit").startswith("Exit keyframes, frame 2")


def testBadJsonReportsLineAndColumn():
    message = problem('[{"opacity": 0},', "enter")
    assert message == "Entrance keyframes aren't valid JSON (line 1, column 17). Check for a missing comma, quote or bracket there."


def testNotAListAndFrameCounts():
    assert problem("{}", "enter") == "Entrance keyframes must be a list of frames in square brackets, like the example in the empty field."
    assert problem(frames({"opacity": 1}), "enter") == "Entrance keyframes need 2 to 12 frames. These have 1."
    assert problem(frames(*[{"opacity": 1}] * 13), "enter") == "Entrance keyframes need 2 to 12 frames. These have 13."
    assert problem(frames(*[{"opacity": 1}] * 12), "enter") is None


def testAFrameThatIsNotAnObject():
    message = problem('[1, {"opacity": 1}]', "enter")
    assert message == 'Entrance keyframes, frame 1: each frame must be in curly braces, like {"opacity": 1}.'


def testTimingKeysAreSentBackToTheLengthFields():
    text = twoFrames({"opacity": 0}, {"iterations": 2})
    assert problem(text, "enter") == "Entrance keyframes, frame 2: iterations comes from the length and easing fields, not from keyframes. Remove it."


def testUnknownKeysCannotBeAnimated():
    text = twoFrames({"backgroundImage": "url(https://example.test/a.png)"})
    assert problem(text, "exit") == "Exit keyframes, frame 1: backgroundImage can't be animated here. Use opacity, transform, filter, clipPath, offset or easing."


def testEasingNamesMatchTheSettingsModel():
    assert keyframes.easingNames == get_args(config.easingNames)


# the save path


def putAnimation(client, **fields):
    return client.put("/api/settings", headers=client.authHeaders, json={"animation": fields})


def detailOf(response):
    return response.json()["detail"][0]


def testSeparateScaleIsRefusedOnSaveAndNothingChanges(client):
    before = client.get("/api/settings", headers=client.authHeaders).json()["animation"]
    response = putAnimation(client, enterEffect="custom", customEnterKeyframes=scaleKey)
    assert response.status_code == 422
    assert detailOf(response)["msg"] == scaleMessage
    assert detailOf(response)["loc"][-1] == "customEnterKeyframes"
    assert client.get("/api/settings", headers=client.authHeaders).json()["animation"] == before


def testBracesInTheMessageStayAsWritten(client):
    response = putAnimation(client, customEnterKeyframes='[1, {"opacity": 1}]')
    assert detailOf(response)["msg"] == 'Entrance keyframes, frame 1: each frame must be in curly braces, like {"opacity": 1}.'


def testValidKeyframesReachOverlays(client):
    assert putAnimation(client, enterEffect="custom", customEnterKeyframes=enterExample).status_code == 200
    animation = client.get("/api/public").json()["config"]["animation"]
    assert animation["customEnterKeyframes"] == enterExample
    assert animation["enterEffect"] == "custom"


def testExitKeyframesAreCheckedAsExitKeyframes(client):
    response = putAnimation(client, customExitKeyframes=scaleKey)
    assert detailOf(response)["msg"].startswith("Exit keyframes, frame 1")
    assert putAnimation(client, exitEffect="custom", customExitKeyframes=exitExample).status_code == 200


def testSchemaDescribesTheKeyframeFields(client):
    properties = client.get("/api/settings/schema").json()["$defs"]["AnimationSettings"]["properties"]
    enter = properties["customEnterKeyframes"]
    assert (enter["widget"], enter["rows"], enter["check"]) == ("textarea", 6, "keyframes")
    assert enter["placeholder"] == enterExample
    assert properties["customExitKeyframes"]["placeholder"] == exitExample
    assert properties["enterEffect"]["enumLabels"]["custom"] == "Custom keyframes"
    assert "custom" in properties["enterEffect"]["enum"]
