# SPDX-License-Identifier: AGPL-3.0-or-later
"""Custom keyframes: the validator, the save refusals and how a settings file on disk is read."""

import json
from pathlib import Path
from typing import get_args

import pytest

from plinkathon import config, keyframes
from plinkathon.engine import Engine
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


def testDashboardCheckLineSaysWhatTheServerSays():
    """keyframefield.js keeps its own copy of the empty-field and size messages; a wording change must reach both."""
    script = (Path(config.__file__).parent / "static" / "keyframefield.js").read_text(encoding="utf-8")
    for message in config.emptyCustomMessages.values():
        assert f'"{message}"' in script
    for kind, title in keyframes.fieldTitles.items():
        assert f'{kind}: "{title}"' in script
        tooLarge = problem("[" + " " * (keyframes.maxBytes + 1) + "]", kind)
        assert tooLarge.startswith(title) and f"`${{keyframeTitles[kind]}}{tooLarge[len(title):]}`" in script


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


# values inside a frame


def oneValue(key, value, kind="enter"):
    """A frame with one value in it, between two plain frames, run through the validator."""
    middle = {"opacity": 0.5, key: value}
    return problem(frames({"opacity": 0}, middle, {"opacity": 1}), kind)


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def testNaNAndInfinityAreBadJson(constant):
    message = problem(f'[{{"opacity": {constant}}}, {{"opacity": 1}}]', "enter")
    assert message == "Entrance keyframes aren't valid JSON (line 1, column 14). Check for a missing comma, quote or bracket there."


def testDeeplyNestedTextIsAProblemNotACrash():
    assert "aren't valid JSON" in problem("[" * 4000, "enter")


@pytest.mark.parametrize(
    "key, value, token",
    [
        ("transform", "url(x)", "url("),
        ("filter", "var(--a)", "var("),
        ("clipPath", "inset(1px);", ";"),
        ("transform", "scale(1) /* x */", "/*"),
        ("transform", "scale(1)\\", "\\"),
        ("transform", "URL(x)", "url("),
        ("filter", "blur(1px) @x", "@"),
        ("transform", "{}", "{"),
    ],
)
def testBlockedTextNamesTheToken(key, value, token):
    expected = f"Entrance keyframes, frame 2: {key} can't contain {token}. Keyframes take plain numbers with px, %, deg, rad or turn."
    assert oneValue(key, value) == expected


def testEscapedBlockedTextIsCaughtOnTheParsedString():
    text = '[{"opacity": 0}, {"opacity": 1, "transform": "\\u0075rl(x)"}]'
    assert "can't contain url(" in problem(text, "enter")


@pytest.mark.parametrize(
    "key, value, name",
    [("transform", "matrix(1,0,0,1,0,0)", "matrix"), ("filter", "drop-shadow(1px 1px red)", "drop-shadow"), ("transform", "translate3d(0,0,0)", "translate3d")],
)
def testFunctionsOutsideTheListAreNamed(key, value, name):
    message = oneValue(key, value)
    assert message.startswith(f"Entrance keyframes, frame 2: {name}() isn't allowed in {key}. Allowed: ")
    assert message.endswith(".")


def testTheAllowedListNamesTheFunctions():
    assert "translateX" in oneValue("transform", "matrix(1,0,0,1,0,0)")
    assert "hue-rotate" in oneValue("filter", "drop-shadow(1px 1px red)")
    assert "inset, circle" in oneValue("clipPath", "polygon(0 0)")


@pytest.mark.parametrize(
    "key, value, call, limit",
    [
        ("transform", "scale(10)", "scale(10)", "4"),
        ("transform", "translateX(4000px)", "translateX(4000px)", "3000px"),
        ("transform", "translateY(400%)", "translateY(400%)", "300%"),
        ("transform", "rotate(4000deg)", "rotate(4000deg)", "3600deg"),
        ("transform", "skewX(85deg)", "skewX(85deg)", "80deg"),
        ("transform", "perspective(20000px)", "perspective(20000px)", "10000px"),
        ("filter", "blur(60px)", "blur(60px)", "40px"),
        ("filter", "brightness(5)", "brightness(5)", "4"),
        ("filter", "grayscale(2)", "grayscale(2)", "1"),
    ],
)
def testPastACapIsRefused(key, value, call, limit):
    assert oneValue(key, value) == f"Entrance keyframes, frame 2: {call} is past the limit of {limit}. Use a smaller value."


def testTooManyFunctionsInOneValueAreRefused():
    nine = " ".join(["rotate(1deg)"] * 9)
    assert "9 functions" in oneValue("transform", nine)
    assert oneValue("transform", " ".join(["rotate(1deg)"] * 8)) is None


@pytest.mark.parametrize("key, value", [("transform", "translateX(10)"), ("transform", "translateX(1e3px)"), ("transform", "rotate(10px)"), ("transform", "scale(2px)"), ("filter", "blur(-3px)"), ("transform", "scale(1"), ("transform", 5), ("transform", ""), ("transform", "translateX(\u0663px)"), ("transform", "translateX(\u00a03px)"), ("transform", "translateX(3px)\u00a0"), ("clipPath", "inset(1px\u00a02px)"), ("transform", "translateX(1px)\u000btranslateY(2px)"), ("transform", "translateX(\u000b3px)")])
def testBadNumbersAndUnitsAreRefused(key, value):
    message = oneValue(key, value)
    assert message.startswith("Entrance keyframes, frame 2: ") and message.endswith(f"in {key} needs a number with px, %, deg, rad or turn.")


@pytest.mark.parametrize("value", ["translateX(0)", "rotate(0)", "translate(0px, 40px)", "scale(1.2) rotate(-10deg)", "perspective(900px) rotateX(-85deg)", "none", "translateX( 12.5% )"])
def testGoodTransformsPass(value):
    assert oneValue("transform", value) is None


@pytest.mark.parametrize("key, value", [("filter", "blur(4px) brightness(150%)"), ("filter", "hue-rotate(90deg) saturate(2)"), ("filter", "none"), ("clipPath", "inset(0 10px 20% 0)"), ("clipPath", "circle(50% at 50% 50%)"), ("clipPath", "circle(30px)"), ("clipPath", "none")])
def testGoodFiltersAndClipPathsPass(key, value):
    assert oneValue(key, value) is None


@pytest.mark.parametrize("value", ["inset()", "inset(1px 2px 3px 4px 5px)", "circle(5px at 1px)", "circle(5px 6px)", "inset(1px) circle(1px)"])
def testBadClipPathsAreRefused(value):
    assert "in clipPath needs a number" in oneValue("clipPath", value)


@pytest.mark.parametrize("value", [2, "0.5", True, -0.1, None])
def testOpacityMustBeANumberFromZeroToOne(value):
    assert oneValue("opacity", value) == "Entrance keyframes, frame 2: opacity must be a number from 0 to 1."


def testOffsetsStayInRangeAndInOrder():
    expected = "Entrance keyframes, frame {n}: offset must be a number from 0 to 1, and not smaller than the frame before."
    assert problem(frames({"offset": 0.5}, {"offset": 0.2}), "enter") == expected.format(n=2)
    assert problem(frames({"offset": 0}, {"offset": 1.5}), "enter") == expected.format(n=2)
    assert problem(frames({"offset": 0}, {"offset": 0.5}, {"offset": 0.5}, {}), "enter") is None


@pytest.mark.parametrize("value", ["wobbly", "cubic-bezier(1.5, 0, 0, 1)", "steps(0)", "steps(1, jump-none)", "linear(0, 1)", 4, "steps(\u0663)", "cubic-bezier(\u0660.2, 0, 0, 1)", "\u00a0smooth", "\x1csmooth", "cubic-bezier(0, 0, 1,\u000b1)", "steps(\u000b3)", "steps(3,\u000bend)"])
def testBadEasingsAreRefused(value):
    expected = "Entrance keyframes, frame 2: easing must be smooth, snappy, bounce, gentle, linear, cubic-bezier(...) or steps(...)."
    assert oneValue("easing", value) == expected


@pytest.mark.parametrize("value", ["bounce", "cubic-bezier(.2, 1.5, .4, 1)", "steps(4, end)", "steps(60)", "linear", " smooth ", "\tsnappy\n"])
def testGoodEasingsPass(value):
    assert oneValue("easing", value) is None


def testAnEntranceCannotEndInvisible():
    expected = "Entrance keyframes, last frame: leave out opacity or set it to 1, so the board ends up visible."
    assert problem(frames({"opacity": 0}, {"opacity": 0}), "enter") == expected
    assert problem(frames({"opacity": 0}, {"transform": "scale(1)"}), "enter") is None


def testAnExitCannotStartInvisible():
    expected = "Exit keyframes, first frame: leave out opacity or set it to 1, so the exit starts from the visible board."
    assert problem(frames({"opacity": 0.5}, {"opacity": 0}), "exit") == expected
    assert problem(frames({"transform": "scale(1)"}, {"opacity": 0}), "exit") is None


def testTheBuiltInFlipPasses():
    flip = frames({"opacity": 0, "transform": "perspective(900px) rotateX(-85deg)"}, {"opacity": 1, "transform": "perspective(900px) rotateX(0deg)"})
    assert problem(flip, "enter") is None


def testTextOverFourKilobytesIsRefused():
    big = frames({"opacity": 0, "transform": "scale(1)"}, {"opacity": 1, "easing": "x" * 5000})
    assert problem(big, "exit") == "Exit keyframes are over 4 KB. Use fewer frames or shorter values."


# the empty and Custom keyframes pair

emptyEnter = "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance."
emptyExit = "Exit is set to Custom keyframes, so add keyframes here or pick another exit."


@pytest.mark.parametrize("field, text, message", [("enterEffect", "customEnterKeyframes", emptyEnter), ("exitEffect", "customExitKeyframes", emptyExit)])
def testCustomEffectWithNoKeyframesIsRefusedOnSave(client, field, text, message):
    for empty in ("", "   "):
        response = putAnimation(client, **{field: "custom", text: empty})
        assert response.status_code == 422
        assert detailOf(response)["msg"] == message
    assert client.get("/api/settings", headers=client.authHeaders).json()["animation"][field] != "custom"


def testCustomEffectOnAnAlreadySavedTextIsFine(client):
    assert putAnimation(client, customEnterKeyframes=enterExample).status_code == 200
    assert putAnimation(client, enterEffect="custom").status_code == 200


# a settings.json on disk

fixturesDir = Path(__file__).parent / "fixtures"


def writeHandEdited(folder, patchFn):
    document = json.loads((fixturesDir / "settings-0.2.0.json").read_text(encoding="utf-8"))
    patchFn(document)
    (folder / "settings.json").write_text(json.dumps(document), encoding="utf-8")
    return document


def testBadKeyframesOnDiskAreClearedAndTheFileStillLoads(tmp_path, capsys):
    def hurt(document):
        document["animation"].update(enterEffect="custom", customEnterKeyframes=scaleKey)

    original = writeHandEdited(tmp_path, hurt)
    settings = Engine(tmp_path).settings
    assert settings.animation.customEnterKeyframes == "" and settings.animation.enterEffect == "fade"
    assert settings.access.apiToken == original["access"]["apiToken"]
    assert not (tmp_path / "settings.broken.json").exists()
    printed = capsys.readouterr().out
    assert printed.count("settings.json: customEnterKeyframes ") == 1
    assert printed.count("settings.json: enterEffect ") == 1
    assert "scale is not supported in OBS 30" in printed


def testCustomEffectWithNoKeyframesKeyOnDiskFallsBackToFade(tmp_path):
    original = writeHandEdited(tmp_path, lambda document: document["animation"].update(exitEffect="custom"))
    assert "customExitKeyframes" not in original["animation"]
    settings = Engine(tmp_path).settings
    assert settings.animation.exitEffect == "fade"
    assert settings.access.apiToken == original["access"]["apiToken"]
    assert not (tmp_path / "settings.broken.json").exists()


def testGoodKeyframesOnDiskLoadUnchangedAndQuietly(tmp_path, capsys):
    def patch(document):
        document["animation"].update(enterEffect="custom", customEnterKeyframes=enterExample, exitEffect="custom", customExitKeyframes=exitExample)

    writeHandEdited(tmp_path, patch)
    animation = Engine(tmp_path).settings.animation
    assert (animation.enterEffect, animation.customEnterKeyframes) == ("custom", enterExample)
    assert (animation.exitEffect, animation.customExitKeyframes) == ("custom", exitExample)
    assert "settings.json" not in capsys.readouterr().out
