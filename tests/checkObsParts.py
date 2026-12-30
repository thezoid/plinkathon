# SPDX-License-Identifier: AGPL-3.0-or-later
"""The parts of tests/checkObs.py. Each takes the running Stage and reports what it saw."""

import json
import time

from checkHarness import call, copyPackage, report, writeWav
from obsHarness import clearShare, sceneName, waitUntil
from obsWindows import browserRole, cpuSeconds

idleSeconds = 60
plainLook = {
    "autoHide": True, "enterEffect": "pop", "enterDurationMs": 650, "enterEasing": "bounce", "exitEffect": "fade", "exitDurationMs": 500, "exitEasing": "smooth",
    "bigEventAt": 0, "ghostBalls": False, "jackpotZoom": False, "holdAfterMs": 1500,
}

# Looks at the overlay from the inside 25 times a second, because every effect here is over in a second or two.
watchScript = """
window.seen = { banner: '', ghosts: 0, zoom: 1, entering: 0, exiting: 0, confetti: 0 };
setInterval(() => {
  const banner = getComputedStyle(els.incoming);
  if (els.incoming.classList.contains('show') && Number(banner.opacity) > 0.5) seen.banner = els.incoming.textContent;
  seen.ghosts = Math.max(seen.ghosts, state.balls.filter((ball) => ball.drop.ghost).length);
  seen.confetti = Math.max(seen.confetti, state.confetti.length);
  seen.zoom = Math.max(seen.zoom, new DOMMatrixReadOnly(getComputedStyle(els.canvas).transform).a);
  const turned = Math.abs(new DOMMatrixReadOnly(getComputedStyle(els.boardBlock).transform).b);
  if (state.presence in seen) seen[state.presence] = Math.max(seen[state.presence], turned);
}, 40);
"""

# The longest time between two frames while a ball is on the board. A page that stands still has one long frame.
stallScript = """
window.__stall = { longest: 0, last: 0 };
(function watch(now) {
  if (state.balls.length && __stall.last) __stall.longest = Math.max(__stall.longest, now - __stall.last);
  __stall.last = now;
  requestAnimationFrame(watch);
})(0);
"""
stallLimitMs = 200  # a source at 30 frames a second has one every 33 ms


def sendSub(stage, user="viewer", count=1):
    call(stage.port, "POST", "/api/events", {"type": "gift" if count > 1 else "sub", "user": user, "count": count})


def presenceIs(stage, wanted, seconds=40):
    return waitUntil(lambda: stage.public()["presence"] == wanted, seconds, 0.05)


def checkOverlay(stage):
    what = "the source" if stage.obs.session else "the page in OBS"  # without the server the pictures come from its browser
    stage.look(plainLook)
    presenceIs(stage, "hidden")
    time.sleep(2)
    hidden, quietFrom = clearShare(stage.picture("hidden")), time.time()
    report(f"{what} is fully transparent while the widget is hidden", hidden == 1, f"{hidden:.1%} is clear")
    time.sleep(3)
    quiet = stage.loudest(quietFrom)
    landed, start = stage.public()["stats"]["drops"], time.time()
    stage.inPage(stallScript)
    sendSub(stage)
    presenceIs(stage, "shown")
    time.sleep(1.5)
    shown = clearShare(stage.picture("shown"))
    report("the board is drawn with clear space around it while a ball falls", 0.2 < shown < 0.9, f"{shown:.1%} is clear")
    isGone = presenceIs(stage, "hidden")
    time.sleep(1)
    after = clearShare(stage.picture("after"))
    report(f"the ball landed, the widget left and {what} is clear again", isGone and after == 1 and stage.public()["stats"]["drops"] == landed + 1, f"{after:.1%} is clear, presence {stage.public()['presence']}")
    longest = stage.inPage("__stall.longest")
    report("the first ball after OBS started never stands still", 0 < longest < stallLimitMs, f"one frame took {longest:.0f} ms")
    print(f"     the longest frame of the first ball took {longest:.0f} ms")
    checkSound(stage, quiet, start)


def checkSound(stage, quiet, start):
    if stage.obs.session:
        loud = stage.loudest(start)
        report("the source is silent at rest and has a level in the OBS mixer during a drop", quiet == 0 and loud > 0.01, f"quiet {quiet}, drop {loud}")
        print(f"     the highest level OBS metered was {loud:.2f} of 1")
        return
    started = stage.inPage("window.__audit.synth")
    report("the page started sounds during a drop", started > 0, f"{started}")
    stage.notChecked("the sound level in the OBS mixer", "that needs the WebSocket server")


def forceSlot(stage, isJackpot):
    """Every ball lands in the fourth slot. Returns the slots as they were."""
    before = call(stage.port, "GET", "/api/settings")["board"]["slots"]
    slots = [{**slot, "mode": "multiply", "value": 5 if isJackpot and i == 3 else 1, "weight": 1 if i == 3 else 0} for i, slot in enumerate(before)]
    call(stage.port, "PUT", "/api/settings", {"board": {"slots": slots, "jackpotAt": 2, "dropDurationMs": 1500}})
    return before


def checkMoments(stage):
    turn = '[{"opacity": 0, "transform": "rotate(40deg)"}, {"opacity": 1, "transform": "rotate(0deg)"}]'
    back = '[{"opacity": 1, "transform": "rotate(0deg)"}, {"opacity": 0, "transform": "rotate(40deg)"}]'
    custom = {"enterEffect": "custom", "exitEffect": "custom", "customEnterKeyframes": turn, "customExitKeyframes": back, "enterDurationMs": 1500, "exitDurationMs": 1500, "enterEasing": "linear", "exitEasing": "linear"}
    boards = call(stage.port, "GET", "/api/settings")["board"]
    with stage.openPage() as page:
        page.call("Runtime.enable")
        page.evaluate(watchScript)
        seen = lambda key: page.evaluate(f"seen.{key}")
        forceSlot(stage, True)
        stage.look({**plainLook, **custom, "jackpotZoom": True, "jackpotShake": False})
        presenceIs(stage, "hidden")
        sendSub(stage)
        presenceIs(stage, "shown")
        report("custom entrance keyframes move the board", seen("entering") > 0.05, f"turned {seen('entering')}")
        presenceIs(stage, "hidden")
        report("a jackpot zooms into its slot", seen("zoom") > 1.2, f"scale {seen('zoom')}")
        report("custom exit keyframes move the board", seen("exiting") > 0.05, f"turned {seen('exiting')}")
        forceSlot(stage, False)
        stage.look({**plainLook, "bigEventAt": 5})
        sendSub(stage, "bigViewer", 5)
        waitUntil(lambda: seen("banner"), 20)
        report("a big gift shows the incoming banner", "bigViewer" in seen("banner"), f"banner {seen('banner')!r}")
        stage.picture("banner")
        presenceIs(stage, "hidden", 60)
        stage.look({**plainLook, "autoHide": False, "ghostBalls": True, "ghostEveryMs": 2000})
        time.sleep(2)  # the board arrives first
        page.evaluate("seen.ghosts = 0")
        waitUntil(lambda: seen("ghosts"), 20)
        report("ghost balls fall while nothing else does", seen("ghosts") > 0)
        time.sleep(0.7)
        stage.picture("ghost")
        checkFlood(stage, page, seen)
        complaints = page.complaints()
        report("none of these effects made the page warn or fail", not complaints, f"{complaints[:3]}")
    call(stage.port, "PUT", "/api/settings", {"board": boards})
    stage.look(plainLook)


def checkFlood(stage, page, seen):
    """A raid with the queue full: a hundred jackpots at once, with confetti for each."""
    forceSlot(stage, True)
    stage.look({**plainLook, "autoHide": False})
    call(stage.port, "PUT", "/api/settings", {"board": {"maxQueuedBalls": 0}})
    stats = lambda: stage.obs.session.ask("GetStats") if stage.obs.session else {"renderTotalFrames": 0, "renderSkippedFrames": 0}
    before = stats()
    page.evaluate("seen.confetti = 0")
    call(stage.port, "POST", "/api/events", [{"type": "sub", "user": f"raider{i}"} for i in range(100)])
    time.sleep(4)
    after, pieces = stats(), seen("confetti")
    print(f"     {pieces} pieces of confetti at most during the flood")
    report("a flood of 100 jackpots reaches the confetti cap and stays under it", 400 < pieces <= 600, f"{pieces} pieces")
    if stage.obs.session:
        frames, late = (after[key] - before[key] for key in ("renderTotalFrames", "renderSkippedFrames"))
        print(f"     OBS was late with {late} of {frames} frames during the flood")


def addObsSources(stage):
    """A text source of each kind and a clip, made by OBS itself with its newest version of each kind."""
    writeWav(stage.folder / "clip.wav", 3)
    session = stage.obs.session
    kinds = session.ask("GetInputKindList")["inputKinds"]
    clip = {"is_local_file": True, "local_file": str(stage.folder / "clip.wav"), "looping": False, "restart_on_activate": False}
    for source, kind, settings in (("Gdi", "text_gdiplus", {"text": "before"}), ("FreeType", "text_ft2_source", {"text": "before"}), ("Clip", "ffmpeg_source", clip)):
        newest = sorted(k for k in kinds if k.startswith(kind))[-1]
        session.ask("CreateInput", sceneName=sceneName, inputName=source, inputKind=newest, inputSettings=settings, sceneItemEnabled=True)


def connectApp(stage, **settings):
    base = {"enabled": True, "host": "127.0.0.1", "port": stage.serverPort, "password": stage.obs.password, "lastDropTextTemplate": "{user} {dropId}", "lastDropTextSource": "Gdi", "dropMediaSource": "Clip"}
    call(stage.port, "PUT", "/api/settings", {"obs": {**base, **settings}})
    time.sleep(0.5)
    return waitUntil(lambda: stage.public()["status"]["obs"] not in ("connecting", "disabled"), 20)


def landAndRead(stage, source, user, count=1):
    """Drops count balls and returns whether the text source ends on the last landing, and the custom events OBS passed on."""
    start, before = time.time(), stage.public()["stats"]["drops"]
    if count == 1:
        sendSub(stage, user)
    else:
        call(stage.port, "POST", "/api/events", [{"type": "sub", "user": f"{user}{n}"} for n in range(count)])
    waitUntil(lambda: stage.public()["stats"]["drops"] == before + count, 60)
    last = stage.public()["recent"][0]
    wanted = f"{last['user']} {last['dropId']}"
    isRight = waitUntil(lambda: stage.obs.session.text(source) == wanted, 5)
    return isRight, wanted, stage.obs.session.since(start, "CustomEvent"), start


def checkActions(stage):
    session = stage.obs.session
    if not session:
        return stage.notChecked("text, clips, custom events, a wrong password and missing sources", "that needs the WebSocket server")
    addObsSources(stage)
    connectApp(stage)
    status = stage.public()["status"]
    report("Plinkathon logs in and reads the OBS version", (status["obs"], status["obsVersion"]) == ("connected", session.ask("GetVersion")["obsVersion"]), f"{status}")
    clipState = lambda: session.ask("GetMediaInputStatus", inputName="Clip")["mediaState"]
    waitUntil(lambda: clipState().endswith("ENDED"), 15)
    isRight, wanted, custom, start = landAndRead(stage, "Gdi", "gdiViewer")
    report("a landing writes the text source (GDI+)", isRight, f"wanted {wanted}, got {session.text('Gdi')}")
    report("the landing starts the clip again", waitUntil(lambda: session.since(start, "MediaInputPlaybackStarted"), 5), clipState())
    payloads = [event for event in custom if event.get("realm") == "plinkathon"]
    report("the landing reaches other OBS tools as one custom event", len(payloads) == 1 and payloads[0]["payload"]["dropId"] in wanted, f"{custom}")
    connectApp(stage, lastDropTextSource="FreeType")
    isRight, wanted, _, _ = landAndRead(stage, "FreeType", "raid", 8)
    report("after eight landings close together the text source (FreeType 2) shows the last one", isRight, f"wanted {wanted}, got {session.text('FreeType')}")
    checkMistakes(stage)


def checkMistakes(stage):
    connectApp(stage, lastDropTextSource="Nope")
    problems = lambda: call(stage.port, "GET", "/api/obs/problems")["problems"]
    waitUntil(problems, 5)
    report("a source OBS does not have is named before anything lands", [p.split(".")[0] for p in problems()] == ['OBS has no source named "Nope"'], f"{problems()}")
    tries = lambda: stage.serverLog().count("[plinkathon] OBS: connecting")
    before = tries()
    connectApp(stage, password="wrong")
    time.sleep(12)
    status = stage.public()["status"]["obs"]
    report("a wrong password is tried once in 12 seconds and the status says what to do", tries() == before + 1 and status.startswith("error: OBS refused the password. Copy it again"), f"{tries() - before} tries, {status}")
    connectApp(stage)
    report("the right password connects after a save", stage.public()["status"]["obs"] == "connected", stage.public()["status"]["obs"])


def checkReconnect(stage):
    """OBS was closed and started again while Plinkathon kept running."""
    if not stage.obs.session:
        return stage.notChecked("Plinkathon finding OBS again after OBS restarts", "that needs the WebSocket server")
    addObsSources(stage)
    report("Plinkathon connects by itself once OBS is back", waitUntil(lambda: stage.public()["status"]["obs"] == "connected", 30), stage.public()["status"]["obs"])
    isRight, wanted, _, _ = landAndRead(stage, "Gdi", "afterRestart")
    report("the first landing after that updates the text", isRight, f"wanted {wanted}, got {stage.obs.session.text('Gdi')}")


def checkUpgrade(stage):
    """Two versions on one port. Nothing here touches the page: it has to notice by itself."""
    for mark, version, age in (("old", "0.0.1", 10), ("new", "0.0.2", 9)):
        stage.runServer(copyPackage(stage.folder / mark, mark, version, age))
        isRunning = waitUntil(lambda: stage.inPage("window.pageMark") == mark, 30, 1)
        report(f"the overlay in OBS runs {version} after an upgrade, with no refresh by hand", isRunning, f"{stage.inPage('window.pageMark')}")
    stage.runServer()


def measure(stage, label):
    """CPU time of OBS and its browser processes over a minute, in milliseconds a second (1000 is one full core)."""
    pids = {stage.obs.process.pid: "OBS", **{pid: browserRole(pid) for pid in stage.obs.browserPids()}}
    before, start = {pid: cpuSeconds(pid) for pid in pids}, time.perf_counter()
    time.sleep(idleSeconds)
    took, sums = time.perf_counter() - start, {}
    for pid, role in pids.items():
        sums[role] = sums.get(role, 0) + ((cpuSeconds(pid) or before[pid]) - before[pid]) * 1000 / took
    print(f"     idle, {label}, {took:.0f} s: " + ", ".join(f"{role} {ms:.1f} ms/s" for role, ms in sorted(sums.items())))
    return sums


def checkIdle(stage):
    """Needs a start without the debugging port, which could cost something itself. One ball lands first, because an audio
    device that stays awake after its first sound costs CPU. It sleeps after 20 s, and a fresh start has work left too."""
    shown = {**plainLook, "autoHide": False}
    stage.look(plainLook)
    landed = stage.public()["stats"]["drops"]
    sendSub(stage)
    hasLanded = waitUntil(lambda: stage.public()["stats"]["drops"] == landed + 1, 40)
    report("a ball with sound landed before the idle cost is measured", hasLanded and presenceIs(stage, "hidden"))
    time.sleep(30)
    rows = {"hidden": measure(stage, "widget hidden")}
    stage.look(shown)
    time.sleep(8)
    rows["shown"] = measure(stage, "widget on screen, ghost balls off")
    stage.look({**shown, "ghostBalls": True, "ghostEveryMs": 8000})
    time.sleep(8)
    measure(stage, "widget on screen, a ghost ball every 8 s (the default)")
    if stage.obs.session:
        item = stage.obs.session.ask("GetSceneItemId", sceneName=sceneName, sourceName="Overlay")["sceneItemId"]
        stage.obs.session.ask("SetSceneItemEnabled", sceneName=sceneName, sceneItemId=item, sceneItemEnabled=False)
        time.sleep(5)
        measure(stage, "source hidden in OBS, ghost balls on")
    stage.look(plainLook)
    costs = [sum(ms for role, ms in row.items() if role != "OBS") for row in rows.values()]
    hasPage = all("renderer" in row for row in rows.values())
    report("OBS's browser processes cost next to nothing while nothing moves", hasPage and max(costs) < 15, f"{json.dumps(rows)}")
