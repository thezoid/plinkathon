# SPDX-License-Identifier: AGPL-3.0-or-later
"""Result payloads and the {placeholder} templates used by outputs and OBS text.

Placeholders are {name}. Unknown names are left as they are, so a stray brace in
a template never breaks a send. Values are escaped for where they land:
  json  text values JSON-escaped (write "{user}" with quotes in a JSON body)
  url   every value URL-encoded
  none  inserted as is
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import quote

placeholder = re.compile(r"\{([a-zA-Z][a-zA-Z0-9]*)\}")

# Namespace of {dropGuid}. Changing it changes every id ever sent to a timer, so it is set once.
dropGuidNamespace = uuid.UUID("e59b4424-4cf6-4f8a-a10a-66ec3d7aeb0b")


def formatClock(ms: float) -> str:
    """2:00, 1:02:03, 1d 01:01:01"""
    totalSeconds = int(round(abs(ms) / 1000))
    days, rem = divmod(totalSeconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    sign = "-" if ms < 0 else ""
    if days:
        return f"{sign}{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
    if hours:
        return f"{sign}{hours}:{minutes:02d}:{seconds:02d}"
    return f"{sign}{minutes}:{seconds:02d}"


def buildPayload(result: dict) -> dict:
    """The public shape of a result: what {json}, webhooks, OBS and /ws consumers get."""
    baseMs = result["baseMs"]
    resultMs = result["resultMs"]
    return {
        "event": "plinko.landed",
        "dropId": result["dropId"],
        "user": result["user"],
        "type": result["type"],
        "tier": result["tier"],
        "count": result["count"],
        "slot": {
            "index": result["slotIndex"],
            "label": result["label"],
            "mode": result["mode"],
            "value": result["slotValue"],
        },
        "baseSeconds": round(baseMs / 1000, 3),
        "resultSeconds": round(resultMs / 1000, 3),
        "bonusSeconds": round((resultMs - baseMs) / 1000, 3),
        "multiplier": round(resultMs / baseMs, 4) if baseMs else 0,
        "jackpot": result.get("jackpot", False),
        "instant": result.get("instant", False),
        "source": result.get("source"),
        "eventId": result.get("eventId"),
        "timestamp": datetime.fromtimestamp(result["ts"] / 1000, tz=timezone.utc).isoformat(),
    }


def templateValues(payload: dict) -> dict:
    """Flat values for templates. Seconds are whole numbers, which most timers want."""
    slot = payload["slot"]
    return {
        "user": payload["user"],
        "type": payload["type"],
        "tier": payload["tier"],
        "count": payload["count"],
        "label": slot["label"],
        "slotIndex": "" if slot["index"] is None else slot["index"],
        "mode": slot["mode"],
        "slotValue": slot["value"],
        "multiplier": payload["multiplier"],
        "baseSeconds": int(round(payload["baseSeconds"])),
        "resultSeconds": int(round(payload["resultSeconds"])),
        "bonusSeconds": int(round(payload["bonusSeconds"])),
        "baseMs": int(payload["baseSeconds"] * 1000),
        "resultMs": int(payload["resultSeconds"] * 1000),
        "bonusMs": int(payload["bonusSeconds"] * 1000),
        "base": formatClock(payload["baseSeconds"] * 1000),
        "result": formatClock(payload["resultSeconds"] * 1000),
        "bonus": formatClock(payload["bonusSeconds"] * 1000),
        "jackpot": "true" if payload["jackpot"] else "false",
        "dropId": payload["dropId"],
        "dropGuid": str(uuid.uuid5(dropGuidNamespace, payload["dropId"])),
        "eventId": payload["eventId"] or "",
        "source": payload["source"] or "",
        "timestamp": payload["timestamp"],
        "json": payload,
    }


def escapeValue(value, mode: str) -> str:
    if mode == "json":
        if isinstance(value, (dict, list)):
            return json.dumps(value, separators=(",", ":"))
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return json.dumps(value)
        return json.dumps(str(value))[1:-1]
    text = json.dumps(value, separators=(",", ":")) if isinstance(value, (dict, list)) else str(value)
    if mode == "url":
        return quote(text, safe="")
    return text


def render(template: str, values: dict, mode: str = "none") -> str:
    def swap(match: re.Match) -> str:
        key = match.group(1)
        return escapeValue(values[key], mode) if key in values else match.group(0)

    return placeholder.sub(swap, template)


def renderUrl(template: str, values: dict) -> str:
    """URL-encode values but leave the template's own scheme, host and separators alone."""
    return render(template, values, "url")


def looksLikeJson(body: str) -> bool:
    return body.lstrip().startswith(("{", "["))


templateVariables = [
    ("user", "Viewer name"),
    ("resultSeconds", "Total seconds from this drop"),
    ("bonusSeconds", "Seconds the board added (negative if it took some)"),
    ("baseSeconds", "Seconds before the board"),
    ("multiplier", "Result divided by base, like 1.5"),
    ("label", "Slot label, like 2x"),
    ("count", "Subs in this ball"),
    ("tier", "1, 2, 3 or prime"),
    ("type", "sub, resub, gift or custom"),
    ("result", "Total time, formatted like 2:30"),
    ("bonus", "Board bonus, formatted"),
    ("jackpot", "true or false"),
    ("dropId", "Unique id for this ball"),
    ("dropGuid", "Unique id for this ball, as a GUID"),
    ("eventId", "The id you sent with the event, if any"),
    ("timestamp", "ISO 8601 time, UTC"),
    ("json", "Everything above as a JSON object"),
]
