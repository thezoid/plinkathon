# SPDX-License-Identifier: AGPL-3.0-or-later
"""Settings model and persistence.

Every field here shows up in the dashboard automatically: the dashboard renders
Settings.model_json_schema(). To add a setting, add a Field with a title (and
optionally a description or widget hint). No JS changes needed.

Widget hints (json_schema_extra={"widget": ...}):
  duration    seconds, typed as 1:30, 90s, 2m
  color       color picker plus hex text
  secret      masked text with Show, Copy, New. Also keeps the field out of exports and defaults
  textarea    multi-line text
  template    multi-line text with the template variable chips underneath
  slots       the plinko slot table
  objectList  a list of sub-models, rendered as editable cards (used for outputs).
              The outputs list also carries `presets`, the Add output list from presets.py
  themeFile   text input with a list of CSS files found in data/themes
  soundFile   text input with the .wav and .ogg files found in data/sounds, a Play button and a status line

Other schema hints (json_schema_extra={"secretPart": ...}):
  headerValues  keeps header names in exports but not their values

redact.py reads these hints from the schema. There is no list of secrets to keep in step.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, ValidationInfo, field_validator, model_validator
from pydantic_core import PydanticCustomError

from . import keyframes, paths
from .filenames import fileNameProblem, problemMessage
from .presets import outputPresets
from .sounds import soundTypes


def widget(name: str, **extra) -> dict:
    return {"widget": name, **extra}


def labels(**names: str) -> dict:
    """Friendly names for a Literal field's options, shown in the dashboard dropdown."""
    return {"enumLabels": names}


def clearOrRefuse(value: str, info: ValidationInfo, kind: str, message: str) -> str:
    """A bad value is cleared with a console line when settings.json is read, and refused on every other path.

    Clearing on load keeps one hand-edited value from resetting the whole file (and the API token with it).
    """
    if info.context and info.context.get("fromDisk"):
        print(f"[plinkathon] settings.json: {info.field_name} was cleared ({message})")
        return ""
    raise PydanticCustomError(kind, message)


def checkKeyframeText(value: str, info: ValidationInfo) -> str:
    """Keyframe text is kept as typed when it passes. A bad one is cleared with a console line when settings.json is read, and refused on every other path."""
    if not value.strip():
        return ""
    kind = "enter" if info.field_name == "customEnterKeyframes" else "exit"
    message = keyframes.problem(value, kind)
    if message is None:
        return value
    if info.context and info.context.get("fromDisk"):
        print(f"[plinkathon] settings.json: {info.field_name} was cleared ({message}). Custom keyframes effects play a fade.")
        return ""
    raise PydanticCustomError("keyframes", message)


def checkFileName(value: str, info: ValidationInfo, extensions: tuple[str, ...], endings: str, example: str) -> str:
    value = value.strip()
    problem = fileNameProblem(value, extensions) if value else None
    if problem is None:
        return value
    return clearOrRefuse(value, info, "fileName", problemMessage(problem, endings, example))


def checkSoundName(value: str, info: ValidationInfo) -> str:
    return checkFileName(value, info, tuple(soundTypes), ".wav or .ogg", "tick.wav")


hexColor = re.compile(r"^#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
colorWord = re.compile(r"^[A-Za-z]{3,20}$")


def checkColor(value: str, info: ValidationInfo) -> str:
    """Empty, a hex color or a plain color word. The overlay checks that a word really is a color."""
    value = value.strip()
    if not value or hexColor.match(value) or colorWord.match(value):
        return value
    return clearOrRefuse(value, info, "color", "use a color like #FF5D8F or a color name, or leave it empty")


effectLabels = labels(
    fade="Fade", pop="Pop up", zoom="Zoom in", slideLeft="Slide, left side", slideRight="Slide, right side",
    slideUp="Slide, bottom edge", slideDown="Slide, top edge", drop="Drop", flip="Flip", none="None (instant)", custom="Custom keyframes",
)
easingLabels = labels(smooth="Smooth", snappy="Snappy", bounce="Bouncy overshoot", gentle="Gentle", linear="Linear")


# board


class PlinkoSlot(BaseModel):
    label: str = Field("1x", max_length=12, title="Label")
    mode: Literal["multiply", "add"] = Field("multiply", title="Mode")
    value: float = Field(1.0, ge=-86400, le=86400, title="Value")
    weight: float = Field(1.0, ge=0, title="Weight")
    color: str = Field("#5BC0EB", title="Color")
    landSound: str = Field("", title="Landing sound", json_schema_extra=widget("soundFile"))
    confetti: Literal["auto", "on", "off"] = Field(
        "auto", title="Confetti", json_schema_extra=labels(auto="Auto (jackpots only)", on="Always", off="Never")
    )
    floaterColor: str = Field("", title="Number color", json_schema_extra=widget("color"))

    @field_validator("landSound")
    @classmethod
    def soundFileName(cls, value: str, info: ValidationInfo) -> str:
        return checkSoundName(value, info)

    @field_validator("floaterColor")
    @classmethod
    def colorValue(cls, value: str, info: ValidationInfo) -> str:
        return checkColor(value, info)


def defaultSlots() -> list[PlinkoSlot]:
    # Weights follow a real 8-row plinko board (binomial), so edges are rare.
    # Average payout with these defaults is about 1.07x.
    spec = [
        ("5x", 5, 1, "#FF5D8F"),
        ("2x", 2, 8, "#F2C14E"),
        ("1.5x", 1.5, 28, "#3DDC97"),
        ("1x", 1, 56, "#5BC0EB"),
        ("0.5x", 0.5, 70, "#9B8AC4"),
        ("1x", 1, 56, "#5BC0EB"),
        ("1.5x", 1.5, 28, "#3DDC97"),
        ("2x", 2, 8, "#F2C14E"),
        ("5x", 5, 1, "#FF5D8F"),
    ]
    return [PlinkoSlot(label=l, mode="multiply", value=v, weight=w, color=c) for l, v, w, c in spec]


class BoardSettings(BaseModel):
    """Slots, odds and pacing. The server rolls every result, so every overlay shows the same outcome and results still go out with no overlay open."""

    model_config = {"title": "Board"}

    enabled: bool = Field(
        True, title="Drop balls", description="Off: events skip the board and go out at their base value right away."
    )
    slots: list[PlinkoSlot] = Field(
        default_factory=defaultSlots,
        min_length=2,
        max_length=17,
        title="Slots",
        description="Rows of pegs = slots minus one. Weight is the relative chance of landing there.",
        json_schema_extra=widget("slots"),
    )
    jackpotAt: float = Field(
        5,
        ge=0,
        title="Jackpot at",
        description="A drop that pays this many times its base or more gets the jackpot treatment. 0 turns it off.",
    )
    dropDurationMs: int = Field(3500, ge=800, le=20000, title="Fall time (ms)")
    dropSpacingMs: int = Field(350, ge=0, le=10000, title="Gap between balls (ms)")
    maxBallsInFlight: int = Field(5, ge=1, le=50, title="Max balls on the board at once")
    maxQueuedBalls: int = Field(
        100,
        ge=0,
        le=5000,
        title="Max balls waiting",
        description="Past this, extra balls are rolled instantly (same odds, no animation) so a huge raid doesn't take an hour.",
    )


# events


class EventSettings(BaseModel):
    """What each event is worth before the board, and how gift bombs are grouped."""

    model_config = {"title": "Subs and gifts"}

    secondsPerSub: float = Field(60, ge=0, title="Base time per tier 1 sub", json_schema_extra=widget("duration"))
    tier1Multiplier: float = Field(1, ge=0, title="Tier 1 multiplier")
    tier2Multiplier: float = Field(2, ge=0, title="Tier 2 multiplier")
    tier3Multiplier: float = Field(5, ge=0, title="Tier 3 multiplier")
    primeMultiplier: float = Field(1, ge=0, title="Prime multiplier")
    kickSecondsPerSub: float = Field(
        60,
        ge=0,
        title="Base time per Kick sub",
        description="Kick sends no tier. A Kick sub, resub or gift with no tier is worth this, times its count.",
        json_schema_extra=widget("duration"),
    )
    resubsCount: bool = Field(True, title="Resubs drop a ball")
    globalMultiplier: float = Field(
        1, ge=0, title="Happy hour multiplier", description="Applied to every event. Set to 2 for double time."
    )
    groupGiftBatches: bool = Field(
        True,
        title="One ball per gift batch",
        description="On: a 50 gift bomb drops one ball worth 50 subs. Off: it splits into several balls.",
    )
    maxBallsPerBatch: int = Field(10, ge=1, le=100, title="Max balls per batch", description="Used when batches are split.")
    giftBatchWindowMs: int = Field(
        1500,
        ge=0,
        le=30000,
        title="Gift grouping window (ms)",
        description="Single gifts from the same gifter inside this window merge into one batch.",
    )
    suppressBombChildren: bool = Field(
        True,
        title="Ignore per-recipient gifts after a bomb",
        description="Twitch sends a bomb event, then one event per recipient. On: only the bomb counts.",
    )
    bombSuppressSeconds: int = Field(
        60, ge=1, le=600, title="Bomb follow-up window (s)", description="How long after a bomb its per-recipient events are ignored."
    )
    customEventsDrop: bool = Field(
        True, title="Custom events drop a ball", description="Tips, bits and anything sent as type custom."
    )


# look


class LookSettings(BaseModel):
    """What viewers see. The preview shows your changes as you make them; open overlays update when you save."""

    model_config = {"title": "Look"}

    boardWidth: int = Field(560, ge=240, le=1600, title="Board width (px)")
    pegScale: float = Field(1, ge=0.4, le=2.5, title="Peg size")
    ballScale: float = Field(1, ge=0.4, le=2.5, title="Ball size")
    rowSpacing: float = Field(0.8, ge=0.5, le=1.6, title="Row spacing")
    feedPosition: Literal["below", "right", "left", "hidden"] = Field(
        "below", title="Recent drops position", json_schema_extra=labels(below="Below the board", right="Right of the board", left="Left of the board", hidden="Hidden")
    )
    feedLength: int = Field(5, ge=1, le=12, title="Recent drops shown")
    floaterShows: Literal["result", "bonus", "label"] = Field(
        "result",
        title="What pops out of the slot",
        json_schema_extra=labels(result="Total time from that drop", bonus="Only what the board added or took", label="The slot label"),
    )
    showBallNames: bool = Field(True, title="Show the viewer's name on their ball")
    growBatchBalls: bool = Field(True, title="Bigger balls for bigger gift batches")
    soundEnabled: bool = Field(
        True, title="Sound effects", description="Peg ticks, landing chimes and a jackpot fanfare. Tick 'Control audio via OBS' on the browser source to mix them."
    )
    soundVolume: int = Field(40, ge=0, le=100, title="Sound volume")
    tickSound: str = Field(
        "",
        title="Peg tick sound",
        description="A .wav or .ogg file from data/sounds. Leave it empty for the built-in tick.",
        json_schema_extra=widget("soundFile"),
    )
    tickVolume: int = Field(100, ge=0, le=100, title="Peg tick volume", description="Share of Sound volume. It sets the built-in sound too.")
    landSound: str = Field(
        "",
        title="Landing sound",
        description="A .wav or .ogg file from data/sounds. Leave it empty for the built-in chime. A slot's own landing sound wins over this one.",
        json_schema_extra=widget("soundFile"),
    )
    landVolume: int = Field(100, ge=0, le=100, title="Landing volume", description="Share of Sound volume. It sets the built-in sound too.")
    jackpotSound: str = Field(
        "",
        title="Jackpot sound",
        description="A .wav or .ogg file from data/sounds. Leave it empty for the built-in fanfare. Slots with their own landing sound play that instead.",
        json_schema_extra=widget("soundFile"),
    )
    jackpotVolume: int = Field(100, ge=0, le=100, title="Jackpot volume", description="Share of Sound volume. It sets the built-in sound too.")
    displayFont: str = Field("Bungee, 'Arial Black', sans-serif", title="Display font")
    bodyFont: str = Field("'Atkinson Hyperlegible', 'Segoe UI', sans-serif", title="Body font")
    textColor: str = Field("#FFF4E0", title="Text", json_schema_extra=widget("color"))
    accentColor: str = Field("#FF5D8F", title="Accent", json_schema_extra=widget("color"))
    pegColor: str = Field("#F2C14E", title="Pegs", json_schema_extra=widget("color"))
    boardColor: str = Field(
        "#2A1E47", title="Board backing", description="Type transparent for none.", json_schema_extra=widget("color")
    )
    bucketTextColor: str = Field("#1E1433", title="Slot label text", json_schema_extra=widget("color"))
    ballColor: str = Field("#FFF4E0", title="Ball: tier 1 and Prime", json_schema_extra=widget("color"))
    tier2BallColor: str = Field("#5BC0EB", title="Ball: tier 2", json_schema_extra=widget("color"))
    tier3BallColor: str = Field("#F2C14E", title="Ball: tier 3", json_schema_extra=widget("color"))
    giftBallColor: str = Field("#FF5D8F", title="Ball: gifts", json_schema_extra=widget("color"))
    themeFile: str = Field(
        "",
        title="Theme file",
        description="Optional CSS file from data/themes (for example neon.css), loaded after the colors above.",
        json_schema_extra=widget("themeFile"),
    )
    customCss: str = Field("", title="Custom CSS", json_schema_extra=widget("textarea"))

    @field_validator("tickSound", "landSound", "jackpotSound")
    @classmethod
    def soundFileName(cls, value: str, info: ValidationInfo) -> str:
        return checkSoundName(value, info)

    @field_validator("themeFile")
    @classmethod
    def plainFileName(cls, value: str, info: ValidationInfo) -> str:
        return checkFileName(value, info, (".css",), ".css", "neon.css")


# animation

# Each effect field that can be Custom keyframes, with the field holding its keyframe text.
# The message is shown when the effect is custom and the text is empty.
customPairs = (
    ("enterEffect", "customEnterKeyframes"),
    ("bigEnterEffect", "customEnterKeyframes"),
    ("exitEffect", "customExitKeyframes"),
)
emptyCustomMessages = {
    "enterEffect": "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance.",
    "bigEnterEffect": "Big entrance is set to Custom keyframes, so add keyframes here or pick another big entrance.",
    "exitEffect": "Exit is set to Custom keyframes, so add keyframes here or pick another exit.",
}

effectNames = Literal["fade", "pop", "zoom", "slideLeft", "slideRight", "slideUp", "slideDown", "drop", "flip", "none", "custom"]
easingNames = Literal["smooth", "snappy", "bounce", "gentle", "linear"]
enterKeyframesExample = '[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]'
exitKeyframesExample = '[{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.6)"}]'


class AnimationSettings(BaseModel):
    """How the widget comes and goes, and how lively the board is. The server waits for the entrance to finish before the first ball falls, so results never fire before viewers can see them."""

    model_config = {"title": "Animations"}

    autoHide: bool = Field(True, title="Hide the widget when nothing is happening", description="Off: always on screen.")
    enterEffect: effectNames = Field(
        "pop", title="Entrance", description="Slides come in from the edge named. Drop falls in from above.", json_schema_extra=effectLabels
    )
    enterDurationMs: int = Field(650, ge=0, le=5000, title="Entrance length (ms)")
    enterEasing: easingNames = Field("bounce", title="Entrance easing", json_schema_extra=easingLabels)
    beatMs: int = Field(250, ge=0, le=5000, title="Pause before the first ball (ms)")
    bigEventAt: int = Field(
        0,
        ge=0,
        le=1000,
        title="Subs for a big moment",
        description="An event with at least this many subs gets the big entrance, a longer pause and the incoming banner. A gift batch counts every sub in it. 0 turns big moments off.",
    )
    bigEnterEffect: effectNames = Field(
        "zoom",
        title="Big entrance",
        description="Plays instead of the entrance for a big moment. Custom keyframes uses the entrance keyframes below.",
        json_schema_extra=effectLabels,
    )
    bigEnterDurationMs: int = Field(1200, ge=0, le=5000, title="Big entrance length (ms)")
    bigEnterEasing: easingNames = Field("bounce", title="Big entrance easing", json_schema_extra=easingLabels)
    bigBeatMs: int = Field(
        1500,
        ge=0,
        le=10000,
        title="Pause before a big moment's ball (ms)",
        description="The incoming banner shows during this pause. If the widget is already on screen, the big ball waits this long and the balls behind it wait too.",
    )
    holdAfterMs: int = Field(3500, ge=0, le=120000, title="Stay on screen after the last landing (ms)")
    exitEffect: effectNames = Field(
        "fade", title="Exit", description="The entrance played backwards: a left-side slide leaves to the left.", json_schema_extra=effectLabels
    )
    exitDurationMs: int = Field(500, ge=0, le=5000, title="Exit length (ms)")
    exitEasing: easingNames = Field("smooth", title="Exit easing", json_schema_extra=easingLabels)
    slideDistance: int = Field(240, ge=0, le=3000, title="Slide distance (px)", description="0 slides from fully off screen.")
    staggerMs: int = Field(
        120, ge=0, le=3000, title="Recent drops follow the board by (ms)", description="0 moves the board and the list together."
    )
    customEnterKeyframes: str = Field(
        "",
        title="Entrance keyframes",
        description="Used when Entrance or Big entrance is Custom keyframes. A list of 2 to 12 frames from hidden to shown. Length and easing come from the fields above. The preview plays a fade until the keyframes pass the check. docs/customizing.md lists what you can use.",
        json_schema_extra=widget("textarea", rows=6, check="keyframes", placeholder=enterKeyframesExample),
    )
    customExitKeyframes: str = Field(
        "",
        title="Exit keyframes",
        description="Used when Exit is Custom keyframes. A list of 2 to 12 frames from shown to hidden. Length and easing come from the fields above. The preview plays a fade until the keyframes pass the check.",
        json_schema_extra=widget("textarea", rows=6, check="keyframes", placeholder=exitKeyframesExample),
    )
    ballEntry: Literal["fall", "pop"] = Field(
        "fall", title="Balls arrive by", json_schema_extra=labels(fall="Falling in from above", pop="Popping in at the top")
    )
    pegWobble: bool = Field(True, title="Pegs wobble when hit")
    ballSquash: bool = Field(True, title="Balls squash on impact")
    ballTrail: bool = Field(True, title="Ball trail")
    bucketPulse: bool = Field(True, title="Slots pulse on landing")
    ghostBalls: bool = Field(
        False,
        title="Ghost balls",
        description="Faint balls roll now and then while the widget is on screen with nothing falling. They have no name, sound or result, and never keep the widget up. Off while Reduce motion is on.",
    )
    ghostEveryMs: int = Field(
        8000,
        ge=2000,
        le=120000,
        title="Time between ghost balls (ms)",
        description="Counted from the last landing, launch or ghost ball.",
    )
    floaterStyle: Literal["rise", "pop", "none"] = Field(
        "rise", title="How it pops out", json_schema_extra=labels(rise="Rise and fade", pop="Pop and hold", none="Don't show it")
    )
    feedAnimation: Literal["slide", "fade", "pop", "none"] = Field(
        "slide", title="New entries in recent drops", json_schema_extra=labels(slide="Slide in", fade="Fade in", pop="Pop in", none="Appear")
    )
    confetti: bool = Field(
        True, title="Confetti on a jackpot", description="Slots set to Always or Never in the slot table override this."
    )
    confettiAmount: int = Field(110, ge=0, le=400, title="Confetti pieces")
    jackpotFlash: bool = Field(True, title="Flash the board on a jackpot")
    jackpotShake: bool = Field(True, title="Shake the board on a jackpot")
    jackpotZoom: bool = Field(
        False,
        title="Zoom toward the slot on a jackpot",
        description="A short zoom into the winning slot and back. Off while Reduce motion is on.",
    )
    reduceMotion: bool = Field(
        False,
        title="Reduce motion",
        description="Plain fades only: no shake, zoom, ghost balls or confetti, and custom keyframes are skipped. Results still play out the same.",
    )

    @field_validator("customEnterKeyframes", "customExitKeyframes")
    @classmethod
    def keyframeText(cls, value: str, info: ValidationInfo) -> str:
        return checkKeyframeText(value, info)

    @model_validator(mode="after")
    def customNeedsKeyframes(self, info: ValidationInfo) -> AnimationSettings:
        """A Custom keyframes effect with no keyframes is refused on save and plays a fade when read from disk.

        A model validator, because field validators do not run for a field the file leaves out.
        """
        fromDisk = bool(info.context and info.context.get("fromDisk"))
        for effectField, textField in customPairs:
            if getattr(self, effectField) != "custom" or getattr(self, textField):
                continue
            if not fromDisk:
                raise PydanticCustomError("keyframes", emptyCustomMessages[effectField])
            print(f"[plinkathon] settings.json: {effectField} is Custom keyframes with no keyframes, so it plays a fade")
            setattr(self, effectField, "fade")
        return self

    def sequence(self, name: str = "normal") -> dict:
        """The entrance fields for a named sequence, so the server's wait and the overlay's animation read the same ones."""
        if name == "big":
            return {"effect": self.bigEnterEffect, "durationMs": self.bigEnterDurationMs, "easing": self.bigEnterEasing, "beatMs": self.bigBeatMs}
        return {"effect": self.enterEffect, "durationMs": self.enterDurationMs, "easing": self.enterEasing, "beatMs": self.beatMs}

    def entranceTotalMs(self, name: str = "normal") -> int:
        seq = self.sequence(name)
        if self.reduceMotion:
            return min(seq["durationMs"], 300) + seq["beatMs"]
        return seq["durationMs"] + self.staggerMs + seq["beatMs"]

    def exitTotalMs(self) -> int:
        if self.reduceMotion:
            return min(self.exitDurationMs, 300)
        return self.exitDurationMs + self.staggerMs


# text


class TextSettings(BaseModel):
    """Every word the overlay shows. Use {user}, {count} and {tier} where they fit."""

    model_config = {"title": "Text"}

    subText: str = Field("{user} subbed", title="Sub")
    primeText: str = Field("{user} subbed with Prime", title="Prime sub")
    tierText: str = Field("{user} subbed at tier {tier}", title="Tier 2 or 3 sub")
    resubText: str = Field("{user} resubbed", title="Resub")
    giftOneText: str = Field("{user} gifted a sub", title="One gift")
    giftManyText: str = Field("{user} gifted {count}", title="Gift batch")
    customText: str = Field("{user} boosted", title="Custom event")
    jackpotText: str = Field("Jackpot!", title="Jackpot banner")
    incomingText: str = Field(
        "Incoming: {user} gifted {count}",
        title="Incoming banner",
        description="Shown during a big moment's pause. Leave it empty for no banner.",
    )
    ballCountText: str = Field("×{count}", max_length=12, title="Count on a batch ball")


# outputs


defaultBody = "{json}"


class OutputTarget(BaseModel):
    name: str = Field("My timer", min_length=1, max_length=40, title="Name")
    enabled: bool = Field(True, title="On")
    fireOn: Literal["land", "drop"] = Field(
        "land",
        title="Send when",
        description="The result is decided before the ball falls, so sending early is safe if your timer lags.",
        json_schema_extra=labels(land="The ball lands", drop="The ball starts falling"),
    )
    method: Literal["POST", "PUT", "GET"] = Field("POST", title="Method")
    url: str = Field("", title="URL", description="Template variables work here too, URL-encoded for you.")
    headers: str = Field("", title="Headers", description="One per line, like Authorization: Bearer abc", json_schema_extra=widget("textarea", rows=2, secretPart="headerValues"))
    bodyTemplate: str = Field(
        defaultBody,
        title="Body",
        description="{json} is the full result. Inside a JSON body, text values are escaped for you, so write \"{user}\" with quotes and {resultSeconds} without.",
        json_schema_extra=widget("template"),
    )
    sign: bool = Field(True, title="Sign with HMAC", description="Adds X-Plinkathon-Signature: sha256=... using the signing secret.")
    skipZero: bool = Field(
        False,
        title="Skip results of 0 seconds",
        description="A ball that lands on 0 seconds sends nothing to this output. Turn this on for timers that turn 0 into a default amount, like Subathon Manager.",
    )
    timeoutMs: int = Field(3000, ge=250, le=30000, title="Timeout (ms)")
    retries: int = Field(
        2,
        ge=0,
        le=5,
        title="Retries",
        description="Tries again after a refused connection or a server error. After no answer in time, or a dropped or reset connection, it tries again only when Safe to resend is on, since the first try may have added the time.",
    )
    resendSafe: bool = Field(
        False,
        title="Safe to resend",
        description="Turn on only if this target ignores a result it already has, so a resend can't add the time twice.",
    )


class OutputSettings(BaseModel):
    """Where results go. Point these at your subathon timer, your bot, or anything that takes an HTTP request."""

    model_config = {"title": "Send results"}

    targets: list[OutputTarget] = Field(
        default_factory=list, max_length=20, title="Outputs", json_schema_extra=widget("objectList", itemTitle="name", presets=outputPresets)
    )
    signingSecret: str = Field(
        default_factory=lambda: secrets.token_urlsafe(24), title="Signing secret", json_schema_extra=widget("secret")
    )

    @field_validator("targets")
    @classmethod
    def uniqueNames(cls, targets: list[OutputTarget]) -> list[OutputTarget]:
        seen: set[str] = set()
        for target in targets:
            base, n = target.name.strip() or "Output", 2
            name = base
            while name.lower() in seen:
                name, n = f"{base} {n}", n + 1
            target.name = name
            seen.add(name.lower())
        return targets


# obs


class ObsSettings(BaseModel):
    """Optional. Talk to OBS 28 or newer over its built-in WebSocket server (Tools, WebSocket Server Settings)."""

    model_config = {"title": "OBS"}

    enabled: bool = Field(False, title="Connect to OBS")
    host: str = Field("127.0.0.1", title="Host")
    port: int = Field(4455, ge=1, le=65535, title="Port")
    password: str = Field("", title="Password", json_schema_extra=widget("secret"))
    broadcastCustomEvents: bool = Field(
        True,
        title="Broadcast results to other OBS WebSocket apps",
        description="Sends a CustomEvent with realm plinkathon. Streamer.bot, SAMMI or Advanced Scene Switcher can react to it.",
    )
    lastDropTextSource: str = Field("", title="Text source for the last drop", description="Optional. Text (GDI+) or Text (FreeType 2).")
    lastDropTextTemplate: str = Field("{user}  {label}  +{result}", title="Last drop text")
    dropMediaSource: str = Field("", title="Media source to play on each landing", description="Optional sound or clip.")
    jackpotMediaSource: str = Field("", title="Media source to play on a jackpot", description="Optional.")


# twitch


# Design choices with no source (research A2): how long a later event from the same viewer counts as the same sub,
# and how long a bot's report of a Twitch event counts as the one Twitch already sent. The owner may edit them.
sameUserWindowSeconds = 600
crossSourceWindowSeconds = 60


class TwitchSettings(BaseModel):
    """Connect your Twitch account so subs, resubs and gifts drop balls without a bot."""

    model_config = {"title": "Twitch"}

    clientId: str = Field(
        "",
        max_length=64,
        title="Client ID",
        description="The Client ID of your own Public Twitch app. The Twitch setup guide shows how to register one. It is not a secret. Changing it signs Twitch out, and you connect again.",
        json_schema_extra={"placeholder": "Paste your Twitch app's Client ID"},
    )
    extraBallOnTierUpgrade: bool = Field(
        False,
        title="Extra ball for a tier upgrade",
        description=f"A viewer who moves to a higher tier within {sameUserWindowSeconds // 60} minutes of subscribing gets another ball. Off: the upgrade counts as the sub they already got.",
    )
    extraBallOnPaidSwitch: bool = Field(
        False,
        title="Extra ball when a gifted or Prime sub turns paid",
        description=f"A viewer whose gifted or Prime sub becomes a paid sub within {sameUserWindowSeconds // 60} minutes gets another ball. Twitch doesn't say which kind the earlier sub was, so this one switch covers both. Off: it counts as the sub they already got.",
    )

    @field_validator("clientId", mode="before")
    @classmethod
    def checkClientId(cls, value, info: ValidationInfo):
        """Surrounding spaces are trimmed (a paste often brings them). Only letters and digits, 64 at most, are kept."""
        text = value.strip() if isinstance(value, str) else value
        if isinstance(text, str) and len(text) <= 64 and re.fullmatch(r"[A-Za-z0-9]*", text):
            return text
        return clearOrRefuse(str(value), info, "clientId", "Use the Client ID from your Twitch app: letters and digits only")


# access


class AccessSettings(BaseModel):
    """Who can send events and change settings."""

    model_config = {"title": "API access"}

    apiToken: str = Field(
        default_factory=lambda: secrets.token_urlsafe(24), title="API token", json_schema_extra=widget("secret")
    )
    allowLocalWithoutToken: bool = Field(
        True,
        title="Trust this PC",
        description="Requests made on this PC to 127.0.0.1 or localhost skip the token. GET hooks always need it. Turn this off if you use a tunnel or proxy: some look the same as this PC.",
    )


class Settings(BaseModel):
    board: BoardSettings = Field(default_factory=BoardSettings)
    events: EventSettings = Field(default_factory=EventSettings)
    twitch: TwitchSettings = Field(default_factory=TwitchSettings)
    overlay: LookSettings = Field(default_factory=LookSettings)
    animation: AnimationSettings = Field(default_factory=AnimationSettings)
    text: TextSettings = Field(default_factory=TextSettings)
    outputs: OutputSettings = Field(default_factory=OutputSettings)
    obs: ObsSettings = Field(default_factory=ObsSettings)
    access: AccessSettings = Field(default_factory=AccessSettings)

    def publicView(self) -> dict:
        """What overlays receive. No secrets, no URLs."""
        return {
            "overlay": self.overlay.model_dump(),
            "animation": self.animation.model_dump(),
            "text": self.text.model_dump(),
            "slots": [s.model_dump() for s in self.board.slots],
            "dropDurationMs": self.board.dropDurationMs,
            "jackpotAt": self.board.jackpotAt,
        }


def loadProblem(err: Exception) -> str:
    """What is wrong with a settings file, by setting name. Never the value: it can be a token or a password."""
    if not isinstance(err, ValidationError):
        return type(err).__name__
    problems = err.errors(include_url=False, include_input=False, include_context=False)
    return "; ".join(": ".join(filter(None, [".".join(map(str, p["loc"])), p["msg"]])) for p in problems)


def whenFree(action, waits=(0.02, 0.05)):
    """Does something with a file, and tries again after each wait: on Windows it fails while a virus scanner or a backup has the file open."""
    for waitSeconds in waits:
        try:
            return action()
        except PermissionError:
            time.sleep(waitSeconds)
    return action()


longWaits = (0.05, 0.15, 0.3)  # for the start and the stop, when nothing moves on stream


def settingsProblem(path: Path) -> str | None:
    """A message when settings.json is there but can't be opened, for the start to print before the server runs."""
    try:
        if path.exists():
            whenFree(lambda: path.open("rb").close(), longWaits)
    except OSError as err:
        return (
            f"settings.json could not be opened ({type(err).__name__}), so Plinkathon did not start. Your settings are as they were. "
            "Another program, such as a backup or a virus scanner, can have the file open: wait a moment or close that program, then start Plinkathon again."
        )
    return None


def atomicWriteJson(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    whenFree(lambda: os.replace(tmp, path))


class SettingsStore:
    def __init__(self, path: Path | None = None):
        self.path = path or paths.dataDir() / "settings.json"
        self.settings = self.load()

    def load(self) -> Settings:
        if self.path.exists():
            try:
                text = whenFree(lambda: self.path.read_text(encoding="utf-8"), longWaits)
                return Settings.model_validate_json(text, context={"fromDisk": True})
            except OSError:  # in use or not allowed: what is in the file can be fine, so defaults must not replace it
                raise
            except Exception as err:  # bad hand edit: keep a copy, start fresh
                backup = self.path.with_suffix(".broken.json")
                os.replace(self.path, backup)
                print(f"[plinkathon] settings.json was invalid ({loadProblem(err)}); moved to {backup.name}")
        settings = Settings()
        atomicWriteJson(self.path, settings.model_dump())
        return settings

    def save(self, settings: Settings) -> None:
        self.settings = settings
        atomicWriteJson(self.path, settings.model_dump())
