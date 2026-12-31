# SPDX-License-Identifier: AGPL-3.0-or-later
"""HTTP + WebSocket layer. One process serves the overlay, the dashboard and the API."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from . import __version__, sourceUrl
from .config import OutputTarget, Settings
from .engine import Engine
from .events import InboundEvent
from .filenames import fileNameProblem
from .keyframes import problem as keyframeProblem
from .redact import withoutSecrets
from .security import requireAuth, requireToken
from .sounds import findSound, listSounds, soundHeaders, soundTypes
from .templates import templateVariables
from .twitchapi import router as twitchRouter

staticDir = Path(__file__).parent / "static"

# Browsers, OBS's included, otherwise guess how long a file stays fresh, and an upgraded overlay would run the old script.
# With this they ask each time. An unchanged file under /static costs one short 304 answer. The two pages are sent whole, and they are small.
alwaysAsk = {"Cache-Control": "no-cache"}


class FreshStaticFiles(StaticFiles):
    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers.update(alwaysAsk)
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = getattr(app.state, "engineFactory", Engine)()
    app.state.engine = engine
    await engine.start()
    print(f"[plinkathon] v{__version__} ready. Settings and API token live in {engine.root}")
    yield
    await engine.stop()


app = FastAPI(
    title="Plinkathon",
    version=__version__,
    lifespan=lifespan,
    docs_url=None,  # FastAPI's two pages run a script from a CDN on this address, where Trust this PC lets it read the token
    redoc_url=None,
    description="A plinko board for subathons. Send sub events in, get modified time out.",
)
app.mount("/static", FreshStaticFiles(directory=staticDir), name="static")
app.include_router(twitchRouter)


def getEngine(request: Request) -> Engine:
    return request.app.state.engine


def validationDetail(err: ValidationError) -> list:
    return json.loads(err.json(include_url=False))


# pages


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse("/dashboard")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(staticDir / "favicon.svg", media_type="image/svg+xml")


@app.get("/dashboard", include_in_schema=False)
async def dashboardPage():
    return FileResponse(staticDir / "dashboard.html", headers=alwaysAsk)


@app.get("/overlay", include_in_schema=False)
async def overlayPage():
    return FileResponse(staticDir / "overlay.html", headers=alwaysAsk)


@app.get("/themes/{name}", include_in_schema=False)
async def themeFile(name: str, engine: Engine = Depends(getEngine)):
    if fileNameProblem(name, (".css",)):
        raise HTTPException(404)
    path = engine.themesDir / name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="text/css", headers=alwaysAsk)


@app.get("/sounds/{name}", include_in_schema=False)
async def soundFile(name: str, engine: Engine = Depends(getEngine)):
    path = findSound(engine.soundsDir, name)
    if path is None:
        raise HTTPException(404)
    return FileResponse(path, media_type=soundTypes[path.suffix.lower()], headers=soundHeaders)


# public reads


@app.get("/api/health", tags=["status"])
async def health():
    return {"ok": True, "version": __version__, "license": "AGPL-3.0-or-later", "source": sourceUrl}


@app.get("/api/public", tags=["status"])
async def getPublic(engine: Engine = Depends(getEngine)):
    """What an overlay gets on connect: look, slots, recent results. No secrets."""
    return engine.helloMessage()


@app.get("/api/settings/schema", tags=["settings"])
async def getSchema():
    return Settings.model_json_schema()


@app.get("/api/settings/defaults", tags=["settings"])
async def getDefaults():
    """Factory settings, minus generated secrets. Used by Reset tab to defaults."""
    return withoutSecrets(Settings().model_dump(), Settings)


@app.post("/api/settings/export", dependencies=[Depends(requireAuth)], tags=["settings"])
async def exportSettings(draft: dict = Body(...)):
    """The settings as typed (saved or not), minus secrets and output header values. Nothing is validated or saved."""
    return withoutSecrets(draft, Settings)


@app.get("/api/templates/variables", tags=["outputs"])
async def getTemplateVariables():
    return [{"name": name, "description": text} for name, text in templateVariables]


@app.get("/api/themes", dependencies=[Depends(requireAuth)], tags=["settings"])
async def getThemes(engine: Engine = Depends(getEngine)):
    return {"folder": str(engine.themesDir), "files": engine.listThemes()}


@app.get("/api/sounds", dependencies=[Depends(requireAuth)], tags=["settings"])
async def getSounds(engine: Engine = Depends(getEngine)):
    """Files in data/sounds with a status each: ok, tooBig, notAudio, tooLong or badName."""
    return listSounds(engine.soundsDir)


# events in


@app.post("/api/events", dependencies=[Depends(requireAuth)], tags=["events"])
async def postEvents(payload: InboundEvent | list[InboundEvent], engine: Engine = Depends(getEngine)):
    """Send subs, resubs, gifts or custom events from Streamer.bot, SAMMI, Firebot or scripts."""
    events = payload if isinstance(payload, list) else [payload]
    if len(events) > 500:
        raise HTTPException(413, "Send at most 500 events per request")
    return {"results": [engine.handleEvent(e) for e in events]}


@app.get("/api/hook", dependencies=[Depends(requireToken)], tags=["events"])
async def getHook(
    type: str = "sub",
    user: str = "anonymous",
    tier: str = "1",
    count: int = Query(1, ge=1, le=10000),
    seconds: float | None = None,
    fromBomb: str = "false",
    id: str | None = None,
    engine: Engine = Depends(getEngine),
):
    """GET version of /api/events for tools that can only fetch a URL (Streamer.bot Fetch URL)."""
    try:
        event = InboundEvent.model_validate(
            {"type": type, "user": user, "tier": tier, "count": count, "seconds": seconds, "fromBomb": fromBomb, "id": id, "source": "hook"}
        )
    except ValidationError as err:
        raise HTTPException(422, validationDetail(err))
    return {"result": engine.handleEvent(event)}


# results out


@app.get("/api/results", dependencies=[Depends(requireAuth)], tags=["results"])
async def getResults(limit: int = Query(50, ge=1, le=200), engine: Engine = Depends(getEngine)):
    """Recent results with delivery status per output."""
    return list(engine.recent)[:limit]


@app.post("/api/results/{dropId}/resend", dependencies=[Depends(requireAuth)], tags=["results"])
async def resendResult(dropId: str, target: str | None = None, engine: Engine = Depends(getEngine)):
    """Resend to every output that failed for this result, or to one named output."""
    if dropId not in engine.byId:
        raise HTTPException(404, "That result is no longer in recent history")
    return {"resending": engine.resend(dropId, target)}


@app.get("/api/stats", tags=["results"])
async def getStats(engine: Engine = Depends(getEngine)):
    return engine.stats


@app.post("/api/outputs/test", dependencies=[Depends(requireAuth)], tags=["outputs"])
async def testOutput(target: OutputTarget, engine: Engine = Depends(getEngine)):
    """Send a sample result to an output as currently typed (saved or not)."""
    return await engine.testOutput(target)


# settings


@app.get("/api/settings", dependencies=[Depends(requireAuth)], tags=["settings"])
async def getSettings(engine: Engine = Depends(getEngine)):
    return engine.settings.model_dump()


def deepMerge(base: dict, patch: dict) -> dict:
    out = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deepMerge(out[key], value)
        else:
            out[key] = value
    return out


@app.put("/api/settings", dependencies=[Depends(requireAuth)], tags=["settings"])
async def putSettings(patch: dict = Body(...), engine: Engine = Depends(getEngine)):
    """Partial updates are fine: send only the sections or fields you want to change."""
    try:
        newSettings = Settings.model_validate(deepMerge(engine.settings.model_dump(), patch))
    except ValidationError as err:
        raise HTTPException(422, validationDetail(err))
    engine.updateSettings(newSettings)
    return newSettings.model_dump()


class KeyframeCheck(BaseModel):
    kind: Literal["enter", "exit"]
    text: str = Field("", max_length=65536)


@app.post("/api/keyframes/check", dependencies=[Depends(requireAuth)], tags=["settings"])
async def postKeyframeCheck(body: KeyframeCheck):
    """Ask the validator about keyframe text as typed (saved or not). A refusal is a normal answer, not a 422."""
    message = keyframeProblem(body.text, body.kind)
    return {"ok": message is None, "message": message or ""}


@app.post("/api/widget/peek", dependencies=[Depends(requireAuth)], tags=["status"])
async def peekWidget(seconds: float = Query(5, ge=0.5, le=600), engine: Engine = Depends(getEngine)):
    """Bring the widget on screen with no event: for placing it in OBS or previewing the entrance and exit."""
    engine.peek(seconds)
    return {"presence": engine.presence}


@app.post("/api/obs/sources", dependencies=[Depends(requireAuth)], tags=["obs"])
async def obsSources(engine: Engine = Depends(getEngine)):
    """The source names in OBS. A POST because it does something: with no connection it logs in again, also after a refused password."""
    await engine.obs.retry()
    inputs = await engine.obs.checkSources()
    return {"status": engine.obs.status, "obsVersion": engine.obs.obsVersion, "inputs": inputs}


@app.get("/api/obs/problems", dependencies=[Depends(requireAuth)], tags=["obs"])
async def obsProblems(engine: Engine = Depends(getEngine)):
    """Sources in the settings that OBS doesn't have or refused to change. The names never go over /ws."""
    return {"problems": list(engine.obs.sourceProblems.values())}


# live updates


@app.websocket("/ws")
async def websocketEndpoint(ws: WebSocket):
    """Read-only stream: hello, config, drop, landed, delivery, status."""
    engine: Engine = ws.app.state.engine
    origin = ws.headers.get("origin")
    if origin and origin != "null" and origin.split("://", 1)[-1] != ws.headers.get("host"):
        await ws.close(code=1008)
        return
    role = ws.query_params.get("role", "overlay")
    await engine.connect(ws, role if role in ("overlay", "preview", "dashboard", "client") else "client")
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        engine.disconnect(ws)
