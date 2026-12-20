---
phase: 06-native-twitch-intake
reviewed: 2026-12-20T00:00:00Z
depth: standard
files_reviewed: 41
files_reviewed_list:
  - README.md
  - docs/architecture.md
  - docs/decisions.md
  - docs/guide/twitch.md
  - docs/handoff.md
  - packaging/smokeTest.ps1
  - plinkathon/app.py
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/events.py
  - plinkathon/eventsub.py
  - plinkathon/static/dashboard.css
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.js
  - plinkathon/static/twitchcard.css
  - plinkathon/static/twitchcard.js
  - plinkathon/static/twitchcopy.js
  - plinkathon/tokens.py
  - plinkathon/twitch.py
  - plinkathon/twitchapi.py
  - plinkathon/twitchauth.py
  - plinkathon/twitchmap.py
  - plinkathon/twitchtokens.py
  - tests/checkTwitchCard.py
  - tests/checkTwitchFlow.py
  - tests/checkTwitchShots.py
  - tests/checkTwitchStates.py
  - tests/checkTwitchStub.py
  - tests/conftest.py
  - tests/fakeeventsub.py
  - tests/faketwitch.py
  - tests/fixtures/README.md
  - tests/test_eventsub.py
  - tests/test_ledger.py
  - tests/test_refresh.py
  - tests/test_secrets.py
  - tests/test_tokens.py
  - tests/test_twitch.py
  - tests/test_twitchapi.py
  - tests/test_twitchauth.py
  - tests/test_twitchmap.py
findings:
  critical: 0
  warning: 4
  info: 6
  total: 10
  necessity: 0
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-12-20
**Depth:** standard
**Files Reviewed:** 41
**Status:** issues_found

## Summary

Phase 6 is in good shape on the security questions the brief singled out. Every new route sits behind the router-level `requireAuth` (invariant 5), the connect answer carries only `userCode`, `verificationUri` and `expiresIn`, and `/ws` and `/api/public` carry one of five status words. I found no path that sends a token, a device code, a login name or Twitch error text to `/ws`, the status route, settings, exports or the log. The dashboard builds every node with `el()` and only draws the approval link for an `https://` URL. The ledger and `SubMemory` behave correctly in the bot-first, Twitch-first and partial-gift orders I traced by hand. The full suite passes in the project venv (574 passed, 2 skipped).

The defects are all in failure handling around the token file and the login task: a user who has just approved can lose the login silently, and a transient read error can delete a good login. None is a security hole, and none corrupts a result (invariants 1 to 3 are unaffected). The `tests/check*.py` Playwright scripts were not read line by line. The pytest files were exercised through the suite rather than audited for assertion quality. No necessity findings were raised.

## Warnings

### WR-01: A failed token save after approval leaves the card stuck on "connecting" with the login lost

**File:** `plinkathon/twitch.py:142-146`
**Issue:** `completeLogin` promises "Never raises into the loop", but only `finishLogin` sits inside the `try`. `self.store.save(result)` can raise `OSError` (read-only or full data folder, antivirus lock, permissions). When it does, the task dies with an unretrieved exception. The status stays at `connecting` (set by `startLogin`), `self.tokens` is never assigned, and `wake` is never set. The streamer approved on Twitch and sees "Connecting to Twitch" forever, with nothing in the log. `TokenUpkeep.keep` already handles this same `OSError` for refreshes, so the two save sites are inconsistent.
**Fix:**
```python
if isinstance(result, TokenSet):
    try:
        self.store.save(result)
    except OSError:
        print("[plinkathon] Twitch: the login could not be saved")
        self.setStatus("error")
        return
    self.tokens = result
    self.loginLost = False
    self.wake.set()
```
Add a test with a store whose `save` raises, and assert the status leaves `connecting`.

### WR-02: Any `OSError` while reading `tokens.json` deletes the saved login

**File:** `plinkathon/tokens.py:66-70`
**Issue:** `except (OSError, ValueError, KeyError, TypeError)` routes a read failure into `discard()`, which deletes the file and logs "unreadable and was removed". A transient `PermissionError` or sharing violation (an antivirus scanner or backup tool holding the file open, common on Windows, the daily driver) therefore destroys a valid login and forces a new device approval. The deletion is only justified for content that cannot be parsed.
**Fix:** Delete only on `ValueError`, `KeyError` or `TypeError`. On `OSError`, return `None` without deleting, print a fixed line, and let the run loop treat it as an error so the next cycle retries:
```python
try:
    text = self.path.read_text(encoding="utf-8")
except OSError:
    print("[plinkathon] tokens.json could not be read. Trying again shortly.")
    raise  # cycle's generic handler sets "error" and backs off
try:
    tokens = TokenSet.fromJson(json.loads(text))
except (ValueError, KeyError, TypeError):
    ...discard as today
```

### WR-03: `store.clear()` failures are unhandled in Disconnect, endLogin and clientIdChanged and leave the source half signed out

**File:** `plinkathon/twitch.py:105`, `plinkathon/twitch.py:156`, `plinkathon/twitch.py:221`
**Issue:** `TokenStore.clear` is `unlink(missing_ok=True)`, which raises `PermissionError` when the file is locked. In `disconnect()` the order is `self.tokens = None`, then `self.store.clear()`, then `setStatus("off")` and `wake.set()`. If `clear()` raises, the route returns 500 after tokens are dropped in memory but before the run loop is told. The EventSub session keeps running and `onNotification` does not check `self.tokens`, so balls keep dropping while the dashboard says the disconnect failed, and the file stays on disk. In `clientIdChanged` the exception escapes `Engine.updateSettings` after `store.save`, so the PUT returns 500 and skips the `config` broadcast although the settings were saved. `endLogin` is called from `afterSession` and `rotate` and would end the run loop iteration.
**Fix:** Do the file delete first inside a `try/except OSError`, and only on success (or after a fixed log line) drop in-memory tokens, set the status and wake the loop. For `disconnect` that gives a clean failure the dashboard's "delete tokens.json in the data folder" toast already describes. For `clientIdChanged` and `endLogin`, catch, log a fixed line, and carry on with the in-memory sign-out so the stale file is at worst discarded on the next `load` (it holds the old Client ID).

### WR-04: A refresh answer that lands after Disconnect or a new login is acted on as if it were current

**File:** `plinkathon/twitchtokens.py:32-40`
**Issue:** `rotate` checks `self.tokens is current` only for the `ok` branch. The `rejected` branch calls `self.endLogin()` unconditionally, and the `unreachable` branch can set status `error`, both after an `await` during which the login may have changed. A Twitch 400 or 401 for the old refresh token arriving after the streamer pressed Disconnect and then completed a new login would delete the new `tokens.json`, null the new tokens and show `needsLogin`. After a plain Disconnect it flips the status from `off` to `needsLogin` and sets `loginLost`, which contradicts the user's explicit choice. The window is a single in-flight refresh (up to 4 s), so it is narrow, but the guard is one line.
**Fix:**
```python
state, fresh = await refreshTokens(...)
if self.tokens is not current:   # Disconnect, Client ID change or a new login landed meanwhile
    return None
if state == "ok":
    self.keep(fresh)
    return fresh
if state == "rejected":
    self.endLogin()
elif self.status != "connected":
    self.setStatus("error")
return None
```

## Info

### IN-01: HTTP 409 on subscription create is treated as success, which can hide an unbound subscription

**File:** `plinkathon/eventsub.py:25`
**Issue:** `409: "ok"` is right after a `session_reconnect` hand-off (subscriptions carry over, and the code correctly does not re-subscribe there). It is less certain after a watchdog loss: if Twitch still has the previous socket's subscription enabled when the new session subscribes, a 409 means the subscription is attached to the old session, and the new session would sit "connected" on keepalives only until Twitch disables the old one. I could not prove this against Twitch; the research note (06-RESEARCH.md:295) chose "409: already exists, treat as success". It is cheap to guard.
**Fix:** Consider a canary: if no notification and only keepalives arrive, nothing can be inferred, so instead on a 409 during a fresh (non hand-off) session either list `GET /helix/eventsub/subscriptions` and check `transport.session_id`, or reconnect after a short delay. At minimum record the assumption in decision 23's known limits.

### IN-02: A revocation with any other status is silently ignored

**File:** `plinkathon/eventsub.py:121-124`, `plinkathon/eventsub.py:130-136`
**Issue:** `revocationEnd` returns `None` for statuses other than `authorization_revoked`, `user_removed` and `version_removed`, and the loop continues. If Twitch revokes one of the three subscriptions for some other reason, the session stays `connected` with a dead subscription and no gap note. The architecture doc says "a revocation ... goes to endLogin", which is only true for two statuses.
**Fix:** Treat any unrecognised revocation status as `SessionEnd("lost", ...)` so the run loop reconnects and re-subscribes, or correct the doc sentence.

### IN-03: `statusWords` is dead

**File:** `plinkathon/twitch.py:27`
**Issue:** `statusWords` is defined and never referenced in `plinkathon/` (the `statusWords` hits in `tests/check*.py` are an unrelated local helper). Meanwhile the "one of five words" guarantee on `/ws` is only enforced by convention, since `setStatus` accepts any string.
**Fix:** Either delete it, or use it: `assert word in statusWords` in `setStatus` (or a test over every `setStatus` call) so invariant 4's "fixed words" claim has a guard.

### IN-04: `Engine.stop()` does not cancel a waiting login task

**File:** `plinkathon/engine.py:99-107`, `plinkathon/twitch.py:112-118`
**Issue:** `stop()` cancels `self.tasks` and in-flight drops, then `twitch.close()` closes the HTTP client. A device-login task (`loginTask`) that is mid-poll is left running against a closed client. It ends harmlessly through the broad `except Exception` in `completeLogin`, but it can log "Task was destroyed but it is pending" on shutdown.
**Fix:** In `TwitchSource.close`, call `task = self.stopLogin()` and await it with `asyncio.gather(task, return_exceptions=True)` before closing the client.

### IN-05: Two small mis-mappings in the device login

**File:** `plinkathon/twitchauth.py:105-106`, `plinkathon/twitchauth.py:90-97`
**Issue:** (a) `startDevice` maps every 4xx, including 429 and 408, to `clientRejected`, so a rate limit tells the streamer "Twitch didn't accept the Client ID ... check it is Public". Only 400 and 401 (and probably 403) say that; 429 and 408 are `unreachable`. (b) `readDevice` accepts `interval: 0` or a negative value, and `finishLogin` then sleeps zero seconds between polls and hammers the token endpoint until the deadline. Twitch sends 5, so this is defensive only.
**Fix:** `if response.status_code in (429, 408): return "unreachable", None` before the 4xx rule, and `interval = max(interval, 1)` in `readDevice` (or in `finishLogin`).

### IN-06: `tokens.json` is written world-readable on POSIX, and a failed write leaves the secret in `tokens.json.tmp`

**File:** `plinkathon/tokens.py:81-89`
**Issue:** `open(tmp, "w")` uses the process umask, so on Linux, macOS or the Docker image the refresh token is created 0644. This matches how `settings.json` holds the API token, and decision 21 documents "protected the way settings.json is", so it is consistent. The refresh token is the more valuable secret, though. Separately, if `json.dump` or `fsync` raises, the `.tmp` file with both tokens is not removed.
**Fix:** Create the temp file with `os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)` (ignored on Windows), and wrap the write in `try/except` that unlinks `tmp` before re-raising.

---

_Reviewed: 2026-12-20_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
