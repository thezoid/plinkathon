# Phase 2: Real-world verification - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.

**Date:** 2026-12-21
**Mode:** autonomous session. Nobody was asked: the recommended option was taken and queued for the owner.

| Question | Taken | Alternatives |
|----------|-------|--------------|
| How does the overlay update after an upgrade? | it reloads itself when the server version changes | headers only, and a manual refresh |
| What happens after a refused password? | stop, say so, try again on save or Fetch OBS sources | keep trying every 5 seconds |
| Where does a wrong source name show? | on the OBS tab, behind the token | in the top bar over `/ws` |
| Which OBS copies? | portable copies in `local/` | the installed OBS with the owner's scenes |
| Streamer.bot | stays in the owner's queue | drive its window by script |

## Decided autonomously

[auto] [Cache] Q: "How does OBS get new files?" → Selected: "no-cache headers and a version in hello" (reversible technical)
[auto] [Reload] Q: "How is a reload loop ruled out?" → Selected: "compare with the page's first hello" (reversible technical)
[auto] [OBS order] Q: "How are updates kept in order?" → Selected: "one worker, one queue" (reversible technical)
[auto] [OBS text] Q: "When is a text counted as sent?" → Selected: "after OBS says so" (reversible technical)
[auto] [Real OBS] Q: "Which OBS and is it in CI?" → Selected: "portable copies, run by hand" (reversible technical: test-only)
