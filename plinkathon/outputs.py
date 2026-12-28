# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sends results to other systems: subathon timers, Streamer.bot, anything with an HTTP endpoint."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import time

import httpx

from .config import OutputTarget
from .templates import looksLikeJson, render, renderUrl


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def parseHeaders(text: str) -> dict[str, str]:
    headers = {}
    for line in text.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            key, value = key.strip(), value.strip().replace("\r", "").replace("\n", "")
            if key and key.lower() != "content-length":  # httpx sets the right one, and a wrong one breaks the request
                headers[key] = value
    return headers


def buildRequest(target: OutputTarget, values: dict, secret: str) -> dict:
    """Pure: turns a target plus template values into method, url, headers, body."""
    url = renderUrl(target.url.strip(), values)
    headers = {"User-Agent": "Plinkathon"}
    headers.update(parseHeaders(render(target.headers, values)))
    body = b""
    if target.method != "GET":
        isJson = looksLikeJson(target.bodyTemplate)
        body = render(target.bodyTemplate, values, "json" if isJson else "none").encode()
        if not any(k.lower() == "content-type" for k in headers):
            headers["Content-Type"] = "application/json" if isJson else "text/plain"
    if target.sign:
        headers["X-Plinkathon-Signature"] = sign(secret, body)
    return {"method": target.method, "url": url, "headers": headers, "body": body}


class OutputDispatcher:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        self.transport = transport
        self.client: httpx.AsyncClient | None = None
        self.tasks: set[asyncio.Task] = set()

    async def start(self) -> None:
        onThisPc = {f"all://{host}": None for host in ("127.0.0.1", "localhost", "[::1]")}  # a proxy set in Windows can't reach these
        self.client = httpx.AsyncClient(transport=self.transport, mounts=onThisPc, follow_redirects=False)

    async def stop(self) -> None:
        if self.tasks:
            await asyncio.wait(self.tasks, timeout=5)
        if self.client:
            await self.client.aclose()

    def spawn(self, coro) -> None:
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def deliver(self, target: OutputTarget, values: dict, secret: str) -> dict:
        """Send with retries. Never raises; returns a delivery record."""
        started = time.monotonic()
        if target.skipZero and values.get("resultSeconds") == 0:
            return skippedRecord()
        if not target.url.strip().startswith(("http://", "https://")):
            return {"ok": False, "status": None, "error": "URL must start with http:// or https://", "attempts": 0, "ms": 0, "mayHaveApplied": False}
        try:
            request = buildRequest(target, values, secret)
        except ValueError as err:  # UnicodeError is a ValueError: a lone surrogate in a viewer name cannot be encoded
            return {"ok": False, "status": None, "error": f"the request could not be built: {err}. Check the URL, Headers and Body.", "attempts": 0, "ms": 0, "mayHaveApplied": False}
        attempts, error, status, mayHaveApplied = 0, None, None, False
        for attempt in range(target.retries + 1):
            attempts = attempt + 1
            outcome = await self.attempt(target, request)
            status = outcome.get("status", status)
            if outcome["ok"]:
                return {"ok": True, "status": status, "error": None, "attempts": attempts, "ms": int((time.monotonic() - started) * 1000)}
            error = outcome["error"]
            mayHaveApplied = mayHaveApplied or outcome["maybeApplied"]
            if outcome["final"]:
                break
            if attempt < target.retries:
                await asyncio.sleep(0.5 * (3**attempt))
        return {"ok": False, "status": status, "error": error, "attempts": attempts, "ms": int((time.monotonic() - started) * 1000), "mayHaveApplied": mayHaveApplied}

    async def attempt(self, target: OutputTarget, request: dict) -> dict:
        """One try. `final` means retrying cannot help or could add the time twice.

        A request that cannot be built or is refused locally, a refused connection and a connect or pool timeout never sent anything.
        Any other transport failure (a timeout waiting for an answer, a reset, a dropped connection) may have reached
        the timer. An HTTP status is retried per the rules below, as decided in docs/decisions.md item 20.
        `maybeApplied` is True for a failure the timer may have acted on, and `deliver` keeps it as `mayHaveApplied`.
        """
        try:
            built = self.client.build_request(
                request["method"], request["url"], headers=request["headers"],
                content=request["body"] or None, timeout=target.timeoutMs / 1000,
            )
            if not built.url.host:
                raise ValueError("no address after http://")
        except (httpx.InvalidURL, ValueError) as err:  # UnicodeError is a ValueError: a non-ASCII character in a header
            return {"ok": False, "error": f"the request could not be built: {err}. Check the URL and Headers.", "final": True, "maybeApplied": False}
        try:
            resp = await self.client.send(built)
        except (httpx.LocalProtocolError, httpx.UnsupportedProtocol):
            # Refused on this PC before anything went out. The error text is left out because it can quote a header value.
            return {"ok": False, "error": "the request was refused before it was sent. Check the URL and Headers for stray characters.", "final": True, "maybeApplied": False}
        except (httpx.ConnectTimeout, httpx.PoolTimeout):
            return {"ok": False, "error": timeoutText(target), "final": False, "maybeApplied": False}  # never connected, so nothing was applied
        except httpx.TimeoutException:
            # The request went out and nothing came back: the timer may have applied it.
            return {"ok": False, "error": timeoutText(target) + ("" if target.resendSafe else notRetriedText), "final": not target.resendSafe, "maybeApplied": True}
        except httpx.ConnectError as err:
            return {"ok": False, "error": describeHttpError(err), "final": False, "maybeApplied": False}  # never connected, so nothing was applied
        except httpx.HTTPError as err:
            # A dropped connection or a reset after sending: the timer may have applied the request.
            return {"ok": False, "error": describeHttpError(err) + ("" if target.resendSafe else notRetriedText), "final": not target.resendSafe, "maybeApplied": True}
        except Exception as err:  # a redirect to something that is no address, for one. An output must never take a result down with it
            return {"ok": False, "error": f"the request failed ({type(err).__name__})" + notRetriedText, "final": True, "maybeApplied": True}
        if isMoved(resp):
            return {"ok": False, "status": resp.status_code, "error": f"HTTP {resp.status_code}: {movedText(resp)}", "final": True, "maybeApplied": resp.status_code in (302, 303)}
        if resp.status_code < 400:
            return {"ok": True, "status": resp.status_code, "maybeApplied": False}
        retryable = resp.status_code >= 500 or resp.status_code == 429  # a 4xx won't fix itself on retry
        return {"ok": False, "status": resp.status_code, "error": f"HTTP {resp.status_code}: {resp.text[:160].strip()}", "final": not retryable, "maybeApplied": resp.status_code >= 500}


def isMoved(resp: httpx.Response) -> bool:
    """True when the answer sends the request elsewhere, so the timer never got it. Many apps answer a request they did take with a 302 or 303, so those count only when they ask for https."""
    here, there = resp.request.url, resp.next_request and resp.next_request.url
    return resp.status_code in (301, 307, 308) or bool(there and (here.scheme, there.scheme, there.host) == ("http", "https", here.host))


def movedText(resp: httpx.Response) -> str:
    """Names the scheme and the host only, because the rest of an address can hold a key."""
    if not resp.next_request:
        return "the address has moved. Put the new one in URL."
    here, there = ((url.scheme, url.netloc.decode()) for url in (resp.request.url, resp.next_request.url))
    if here == there:
        return "this address wants another path. Check the end of URL, often for a / that is missing or too much."
    return f"the address has moved to {there[0]}://{there[1]}. Put the new one in URL."


notRetriedText = ". Not retried, because the first try may have added the time. Check your timer, then resend if it's missing."


def timeoutText(target: OutputTarget) -> str:
    return f"no answer within {target.timeoutMs} ms"


def skippedRecord() -> dict:
    """A result that was deliberately not sent. ok is True so it is never shown as failed or offered for resend."""
    return {"ok": True, "skipped": True, "status": None, "error": None, "attempts": 0, "ms": 0}


def cutOffRecord(at: int) -> dict:
    """For a send that was under way when Plinkathon stopped. Nobody knows whether it arrived, so it is shown as failed and not sent again."""
    error = "Plinkathon stopped while it sent this. Check your timer, then resend if it's missing."
    return {"ok": False, "status": None, "error": error, "attempts": 1, "ms": 0, "at": at, "mayHaveApplied": True}


def neverArrived(record: dict | None) -> bool:
    """True when sending can't add the time twice: nothing was sent, or the other side surely never got it."""
    return record is None or (not record["ok"] and record.get("mayHaveApplied") is False)


def describeHttpError(err: Exception) -> str:
    if isinstance(err, httpx.ConnectError):
        return "could not connect. Is the other app running and listening on that port?"
    return str(err) or err.__class__.__name__
