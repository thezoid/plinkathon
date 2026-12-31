---
phase: 06
fixed_at: 2026-12-20T00:00:00Z
review_path: .planning/phases/06-native-twitch-intake/06-REVIEW.md
iteration: 2
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 06: Code Review Fix Report

**Fixed at:** 2026-12-20
**Source review:** .planning/phases/06-native-twitch-intake/06-REVIEW.md
**Iteration:** 2

**Summary:**
- Findings in scope: 1
- Fixed: 1
- Skipped: 0

## Fixed Issues

### WR-05: Cancel login or Disconnect with a locked file cancels the login, then returns 500 and leaves the status on "connecting"

**Files modified:** `plinkathon/twitch.py`, `tests/test_twitchapi.py`
**Commit:** 6577193
**Status:** fixed: requires human verification (state-handling logic change)
**Applied fix:** `TwitchSource.disconnect()` now raises the `OSError` (the route's fixed `deleteFailed` 500) only when `self.tokens is not None`. With no tokens, a locked `tokens.json` no longer aborts the sign-out: the status goes to `off`, the run loop wakes, and `fileStuck` (already set by `clearStore`) keeps the run loop from reloading the stale file. A signed-in source keeps the file-first, fail-loudly behaviour, so a retry can still finish the job. Error copy is unchanged and no Twitch text reaches the page.

New test `testCancellingALoginWithALockedStaleFileGoesOffInsteadOfSticking`: connect, lock the file, `endLogin()`, Connect (status `connecting`), Disconnect, then assert 200, status `off`, no tokens and `fileStuck` True. It fails without the fix and passes with it.

## Verification

Run in the project checkout on branch `worktree-auto-20261220-171904` (no extra worktree created; the session already runs in an isolated one). Full suite with the project venv: 582 passed, 2 skipped. No em dashes in the touched files.

---

_Fixed: 2026-12-20_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_
