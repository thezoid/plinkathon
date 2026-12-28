---
phase: "02"
review: 02-REVIEW.md
fixed: 26
documented: 1
refuted: 1
open: 0
---

# Phase 02: what became of each finding

`e54b52e` and `bf00776` hold the code. Each behavior change has a test, and each new test was run on the code before the fixes and failed there: 11 in pytest, 1 line in `checkSounds.py`, 1 in `checkMomentsDashboard.py` and 3 in `checkExport.py`. The two checks in `checkObsParts.py` were tightened and then passed in both OBS versions.

| Finding | Severity | Result | Where and how |
| :-- | :-- | :-- | :-- |
| server-1 | warning | fixed | e54b52e: a failed write prints one line, the landing goes on, the queue is saved again every second |
| server-2 | warning | fixed | e54b52e: the ball is marked in queue.json before the early send (decision 4) |
| server-3 | warning | fixed | bf00776: any save tries again, and the message names Fetch OBS sources |
| server-4 | warning | fixed | e54b52e, for auto-hide off: leftover balls wait for an entrance. With auto-hide on they did already. An overlay that comes back later than the entrance still misses the first ball, whose result is sent either way |
| server-5 | info | fixed | bf00776: the button waits for the attempt with the settings just saved |
| server-6 | info | fixed | e54b52e: every waiting time moves with the clock, gift batches and bomb budgets too, which the finding did not name. The 60 second memory for double Twitch notifications only lasts longer by the step |
| server-7 | info | fixed | e54b52e for outputs on this PC, bf00776 for OBS, which is never reached through a proxy now. websockets 15 is the new floor |
| front-1 | warning | fixed | bf00776: no sound is started on a device that has not woken after a second |
| front-2 | warning | fixed | bf00776: the form goes back to what it was |
| front-3 | warning | fixed | bf00776: an open token dialog is left alone |
| front-4 | info | fixed | bf00776: an import leaves the OBS host and port alone |
| security-1 | warning | fixed | bf00776: the route is a POST, so the Origin check covers it |
| security-2 | warning | fixed | bf00776: the same change as front-4 |
| security-3 | info | fixed | documents: decision 27 has a narrower title and says that the outputs list is replaced whole |
| security-4 | info | documented | documents: the reason in T-02-05 is corrected. No code: a late text still ends on the newest result, and a late custom event is worth more than a lost one |
| security-5 | info | fixed | e54b52e: the line names the setting only |
| security-6 | info | fixed | documents: the handoff has the row. The two figures of the control runs are marked as not saved |
| claims-1 | warning | fixed | documents: the same row, with the idle figures |
| claims-2 | warning | fixed | the check script label and documents: for 33.0.3 the pictures are said to come from the page inside OBS |
| claims-3 | warning | fixed | bf00776: the page is true now, see server-3 |
| claims-4 | warning | fixed | documents: handoff item 7 lists the sounds that never played in OBS |
| claims-5 | warning | fixed | bf00776: the count starts at 0 before the flood and has to pass 400. Both versions reached 600 |
| claims-6 | info | fixed | bf00776: all browser processes are judged together, and a run without a renderer fails |
| claims-7 | info | fixed | documents: page 11 has the row |
| claims-8 | info | refuted | the file times of the saved pictures do show six runs, four of them on 30.2.3 |
| claims-9 | info | fixed | documents: page 08 says one event for a landing |
| claims-10 | info | fixed | documents and the comment in app.py: only files under /static answer 304 |
| claims-11 | info | fixed | documents: the backlog line says what is left for OBS 33 |
