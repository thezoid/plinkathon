---
phase: 06-native-twitch-intake
fixed_at: 2026-12-20T00:00:00Z
review_path: .planning/phases/06-native-twitch-intake/06-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 6: Code Review Fix Report

**Fixed at:** 2026-12-20
**Source review:** .planning/phases/06-native-twitch-intake/06-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4 (critical_warning: 0 critical, 4 warning)
- Fixed: 4
- Skipped: 0

The six Info findings (IN-01 to IN-06) are out of scope for `critical_warning` and remain in REVIEW.md.

Verification ran in this worktree (`.claude/worktrees/auto-20261220-171904`) with the main checkout's venv: full suite `581 passed, 2 skipped` (was 574 passed before the fixes, plus 7 new tests). No em dashes in the touched files. No fixer worktree was created: the session already runs in an isolated worktree and the caller said to commit on the current branch.

## Fixed Issues

### WR-04: A refresh answer that lands after Disconnect or a new login is acted on as if it were current

**Files modified:** `plinkathon/twitchtokens.py`, `tests/test_refresh.py`
**Commit:** f1eb8c9
**Applied fix:** `rotate` now returns `None` at once when `self.tokens is not current` after the refresh await, before looking at the outcome, so `rejected` and `unreachable` answers can no longer end a newer login or flip `off` to `needsLogin`/`error`. Test: a refresh that resolves after a Disconnect (rejected and unreachable) leaves status `off` and `loginLost` false.

### WR-01: A failed token save after approval leaves the card stuck on "connecting" with the login lost

**Files modified:** `plinkathon/twitch.py`, `tests/test_twitchapi.py`
**Commit:** d6f96ab
**Applied fix:** `completeLogin` wraps `store.save` in `try/except OSError`. On failure it prints a fixed line (no token or Twitch text), sets status `error` and returns without assigning tokens. Test: a store whose `save` raises moves the status from `connecting` to `error` and logs the fixed line.

### WR-02: Any `OSError` while reading `tokens.json` deletes the saved login

**Files modified:** `plinkathon/tokens.py`, `tests/test_tokens.py`
**Commit:** daa570b
**Applied fix:** `TokenStore.load` reads the text in its own `try`. An `OSError` prints a fixed line and re-raises, so the file is kept and the run loop's generic handler sets `error` and backs off. Only `ValueError`, `KeyError` and `TypeError` (unparseable content) still discard. Test: a locked read raises, the file survives, `discarded` stays false, and a later load succeeds.

### WR-03: `store.clear()` failures are unhandled in Disconnect, endLogin and clientIdChanged

**Files modified:** `plinkathon/twitch.py`, `plinkathon/twitchapi.py`, `tests/test_twitchapi.py`
**Commit:** ed3f30a
**Status:** fixed: requires human verification (state handling and ordering logic)
**Applied fix:** New `TwitchSource.clearStore()` deletes the file, logs a fixed line on `OSError` and reports success.
- `disconnect` deletes the file before dropping any state. On failure it raises `OSError`, the route answers 500 `{"code": "deleteFailed"}`, and the login stays intact so the dashboard's existing "Press Disconnect Twitch again, or delete tokens.json" toast is accurate and a retry finishes the job.
- `clientIdChanged` and `endLogin` log and carry on with the in-memory sign out.
- Addition beyond the review text: a `fileStuck` flag, set when a delete fails. Without it `endLogin` wakes the run loop, which reloads the stale file and hits Twitch again with no backoff. `cycle` skips `store.load` while the flag is set; a successful delete or a saved new login clears it.
Tests: Disconnect with a locked file returns 500, keeps status `connected` and the file, and succeeds on retry; a Client ID change with a locked file still returns 200 and goes `needsLogin`; a dead login with a locked file is not reloaded by the run loop.

---

_Fixed: 2026-12-20_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
