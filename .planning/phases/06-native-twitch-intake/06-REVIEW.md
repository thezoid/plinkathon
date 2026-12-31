---
phase: 06-native-twitch-intake
reviewed: 2026-12-20T00:00:00Z
depth: standard
iteration: 2
files_reviewed: 10
files_reviewed_list:
  - plinkathon/twitch.py
  - plinkathon/twitchapi.py
  - plinkathon/tokens.py
  - plinkathon/twitchtokens.py
  - plinkathon/eventsub.py
  - plinkathon/twitchauth.py
  - plinkathon/engine.py
  - tests/test_refresh.py
  - tests/test_twitchapi.py
  - tests/test_tokens.py
findings:
  critical: 0
  warning: 1
  info: 8
  total: 9
  necessity: 0
status: issues_found
---

# Phase 6: Code Review Report (iteration 2)

**Reviewed:** 2026-12-20
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

Re-review of the four fix commits (f1eb8c9, d6f96ab, daa570b, ed3f30a) against the iteration 1 findings. WR-01, WR-02 and WR-04 are resolved and I found no regression in them. WR-03 is resolved for the cases the review named, but the new `disconnect()` ordering introduces one new defect: when a login is waiting and the saved file cannot be deleted, Disconnect or Cancel login cancels the task, then fails with a 500 and leaves the status stuck on `connecting` with no task behind it (WR-05).

Checks on the points the caller asked about:

- State ordering: `disconnect` now deletes the file before touching `tokens`, `loginLost`, `gap` or status, and there is no `await` between the delete and the state drops, so a signed-in source is left untouched on failure (correct). `endLogin` and `clientIdChanged` still sign out in memory and set `fileStuck`. `rotate` now returns before acting on any refresh answer when `self.tokens is not current`, which also covers the `ok` branch (the rotated token is dropped on purpose after a Disconnect).
- `fileStuck`: set only by `clearStore`, cleared by a successful delete or a saved login. It cannot hide a valid file for long: it is only ever True with `tokens` set (a failed Disconnect, which a retry clears) or after `endLogin` or `clientIdChanged`, where the stale file is dead or holds the old Client ID. It is in memory only, so a restart reloads the file, and a dead login is then ended again by the normal 401 path.
- 500 `deleteFailed`: the body is the fixed code only. The route catches `OSError` around the whole `disconnect()`, which is fine because `revokeQuietly` swallows everything and `gather(..., return_exceptions=True)` returns the cancel.
- Outputs never raise: the fixes touch the login and token paths only; `OutputDispatcher` is not involved.
- No Twitch text to the page or log: every new `print` is a fixed line (checked `twitch.py:118`, `:158`, `tokens.py:70`) and the tests assert no token sentinel in the output. `/ws` still carries only the five status words.
- The full suite passes in the project venv (581 passed, 2 skipped).

## Warnings

### WR-05: Cancel login or Disconnect with a locked file cancels the login, then returns 500 and leaves the status on "connecting"

**File:** `plinkathon/twitch.py:168-175` (with `plinkathon/twitchapi.py:41-44`, `plinkathon/static/twitchcard.js:274`)
**Issue:** `disconnect()` calls `stopLogin()` and awaits the cancelled task first, and only then calls `clearStore()`. `completeLogin` re-raises `CancelledError` without setting a status, so cancelling a waiting login leaves the status at `connecting`. If `clearStore()` then fails, `disconnect` raises, the route answers 500, and nothing resets the status. This is reachable in the exact state the `fileStuck` flag creates: a dead login whose file could not be deleted (`endLogin`, status `needsLogin`, `tokens is None`, `fileStuck` True), the streamer presses Connect (status `connecting`, a login task is waiting), then presses Cancel login. The task is gone, the answer is 500 (the card shows the `cancelFailed` toast), and the status stays `connecting` on the card, `/ws` and `/api/public` while there is no login task. Every further Cancel returns 500 again (no task to cancel, delete still fails) until the file unlocks or the app restarts. The "nothing changed, so pressing Disconnect again can finish the job" comment is wrong for this path, because the cancel did change state.
**Fix:** Only a signed-in source needs the file-first, fail-loudly rule. When there are no tokens, there is nothing to protect, so finish the sign-out in memory and let the stale file be handled by `fileStuck`:
```python
task = self.stopLogin()
if task is not None:
    await asyncio.gather(task, return_exceptions=True)
deleted = self.clearStore()
if not deleted and self.tokens is not None:
    raise OSError("tokens.json could not be deleted")
dropped, self.tokens = self.tokens, None
...
```
Alternatively set the status back (`needsLogin` if `loginLost` and a Client ID is saved, else `off`) before raising. Add a test: locked file, `endLogin()`, Connect, then Disconnect, and assert the status leaves `connecting`.

## Info

### IN-01: HTTP 409 on subscription create is treated as success, which can hide an unbound subscription

**File:** `plinkathon/eventsub.py:25`
**Issue:** `409: "ok"` is right after a `session_reconnect` hand-off (subscriptions carry over, and the code correctly does not re-subscribe there). It is less certain after a watchdog loss: if Twitch still has the previous socket's subscription enabled when the new session subscribes, a 409 means the subscription is attached to the old session, and the new session would sit "connected" on keepalives only until Twitch disables the old one. I could not prove this against Twitch; the research note (06-RESEARCH.md:295) chose "409: already exists, treat as success". It is cheap to guard.
**Fix:** On a 409 during a fresh (non hand-off) session, either list `GET /helix/eventsub/subscriptions` and check `transport.session_id`, or reconnect after a short delay. At minimum record the assumption in decision 23's known limits.

### IN-02: A revocation with any other status is silently ignored

**File:** `plinkathon/eventsub.py:121-124`, `plinkathon/eventsub.py:130-136`
**Issue:** `revocationEnd` returns `None` for statuses other than `authorization_revoked`, `user_removed` and `version_removed`, and the loop continues. If Twitch revokes one of the three subscriptions for some other reason, the session stays `connected` with a dead subscription and no gap note. The architecture doc says "a revocation ... goes to endLogin", which is only true for two statuses.
**Fix:** Treat any unrecognised revocation status as `SessionEnd("lost", ...)` so the run loop reconnects and re-subscribes, or correct the doc sentence.

### IN-03: `statusWords` is dead

**File:** `plinkathon/twitch.py:27`
**Issue:** `statusWords` is defined and never referenced in `plinkathon/` (re-checked after the fixes). The "one of five words" guarantee on `/ws` is only enforced by convention, since `setStatus` accepts any string.
**Fix:** Delete it, or use it: `assert word in statusWords` in `setStatus` so invariant 4's "fixed words" claim has a guard.

### IN-04: `Engine.stop()` does not cancel a waiting login task

**File:** `plinkathon/engine.py:99-107`, `plinkathon/twitch.py:97-102`
**Issue:** `stop()` cancels `self.tasks` and in-flight drops, then `twitch.close()` closes the HTTP client. A device-login task (`loginTask`) that is mid-poll is left running against a closed client. It ends harmlessly through the broad `except Exception` in `completeLogin`, but it can log "Task was destroyed but it is pending" on shutdown.
**Fix:** In `TwitchSource.close`, call `task = self.stopLogin()` and await it with `asyncio.gather(task, return_exceptions=True)` before closing the client.

### IN-05: Two small mis-mappings in the device login

**File:** `plinkathon/twitchauth.py:105-106`, `plinkathon/twitchauth.py:90-97`
**Issue:** (a) `startDevice` maps every 4xx, including 429 and 408, to `clientRejected`, so a rate limit tells the streamer "Twitch didn't accept the Client ID ... check it is Public". Only 400 and 401 (and probably 403) say that; 429 and 408 are `unreachable`. (b) `readDevice` accepts `interval: 0` or a negative value, and `finishLogin` then sleeps zero seconds between polls and hammers the token endpoint until the deadline. Twitch sends 5, so this is defensive only.
**Fix:** `if response.status_code in (429, 408): return "unreachable", None` before the 4xx rule, and `interval = max(interval, 1)` in `readDevice` (or in `finishLogin`).

### IN-06: `tokens.json` is written world-readable on POSIX, and a failed write leaves the secret in `tokens.json.tmp`

**File:** `plinkathon/tokens.py:87-95`
**Issue:** `open(tmp, "w")` uses the process umask, so on Linux, macOS or the Docker image the refresh token is created 0644. This matches how `settings.json` holds the API token, and decision 21 documents "protected the way settings.json is", so it is consistent. The refresh token is the more valuable secret, though. Separately, if `json.dump` or `fsync` raises, the `.tmp` file with both tokens is not removed. The WR-01 and WR-02 fixes make a failed save more visible, but not cleaner: the leftover temp file remains.
**Fix:** Create the temp file with `os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)` (ignored on Windows), and wrap the write in `try/except` that unlinks `tmp` before re-raising.

### IN-07: A failed save sets `error` even when a session is live

**File:** `plinkathon/twitch.py:154-160`
**Issue:** The new save-failure branch calls `setStatus("error")` unconditionally, while the neighbouring `elif self.tokens is None` guards on there being no login. `startLogin` leaves the status alone when `self.tokens` is set, so a second login (possible through the API; the card only offers Cancel or Disconnect while connected) that fails to save flips a healthy `connected` source to `error` on `/ws` while old tokens keep delivering events. The status stays wrong until the next reconnect.
**Fix:** `if self.tokens is None: self.setStatus("error")` before the `return`, and keep the log line either way.

### IN-08: A locked `tokens.json` that `load` must discard raises, logs "was removed" untruthfully and bypasses `fileStuck`

**File:** `plinkathon/tokens.py:72-79`, `plinkathon/tokens.py:81-85`
**Issue:** After the WR-02 change `load` can still raise an `OSError` from `discard()` (corrupt content or a Client ID mismatch, with the delete refused). For corrupt content the fixed line "was unreadable and was removed" is printed before the delete is attempted, so it is printed again on every backoff retry while the file is still there. The raise goes to the run loop's generic handler, which reports `error` and retries, instead of the `needsLogin` state `endLogin` and `clientIdChanged` reach for the same locked file, because `discard()` calls `self.clear()` directly and not `TwitchSource.clearStore`. Reachable after a restart with a stuck file from an earlier session; never a data loss.
**Fix:** Print the "removed" line after the delete succeeds, and let `discard()` swallow the `OSError` (return `None` with `discarded = True`), so the source lands on `needsLogin` and the stale file is replaced by the next save.

---

_Reviewed: 2026-12-20_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
