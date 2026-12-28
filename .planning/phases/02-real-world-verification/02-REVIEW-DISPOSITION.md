---
phase: "02"
review: 02-REVIEW.md
second_review: 25 findings, all fixed
fixed: 26
documented: 1
refuted: 1
open: 0
---

# Phase 02: what became of each finding

`e54b52e` and `bf00776` hold the code. A second review of these fixes found 25 more things, see the end of this page. Not each behavior change had a test after this round: the second review took out 22 fixes one by one, and the tests did not notice all of them. Each test that was new was run on the code before the fixes and failed there: 11 in pytest, 1 line in `checkSounds.py`, 1 in `checkMomentsDashboard.py` and 3 in `checkExport.py`. The two checks in `checkObsParts.py` were tightened and then passed in both OBS versions.

| Finding | Severity | Result | Where and how |
| :-- | :-- | :-- | :-- |
| server-1 | warning | fixed | e54b52e: a failed write prints one line, the landing goes on, the queue is saved again every second |
| server-2 | warning | fixed | e54b52e marked the ball in queue.json before the early send. Replaced in dfaf80c: every send is written to results.jsonl before it goes out, so a cut-off one is shown and can be sent again (decision 4) |
| server-3 | warning | fixed | bf00776: any save tries again, and the message names Fetch OBS sources |
| server-4 | warning | fixed | e54b52e, for auto-hide off: leftover balls wait for an entrance. With auto-hide on they did already. An overlay that comes back later than the entrance still misses the first ball, whose result is sent either way |
| server-5 | info | fixed | bf00776: the button waits for the attempt with the settings just saved |
| server-6 | info | fixed | e54b52e moved every waiting time when the clock went back. Replaced in dfaf80c: waits use a clock that nobody sets, so a step forward is covered too. The memory for double Twitch notifications is 600 seconds, not 60 as this row said, and is on that clock as well |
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
| security-6 | info | fixed | documents, late: the handoff row was missing when this page first said it was there. It was added on 2026-12-28 with the phase gate. The two figures of the control runs are marked as not saved |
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

## The second review

Four reviewers read the fixes, the release workflow, the threats of phases 2 and 8 and the goals of the milestone at `1a450a4` on 2026-12-28, and each finding was checked by a second agent. 25 findings, all confirmed, all fixed. New tests for the code findings were run on `1a450a4` first and failed there, except the two that came last (a late output cut off after the landing, and a torn line in the log), which ran on the new code only.

| Findings | What was wrong | Fixed in |
| :-- | :-- | :-- |
| fixes-1 to fixes-8, threats-1 | an early send cut off by a restart was lost without a word, a clock set forward was not covered, a raid while the queue file was locked waited for the disk on every ball, a Content-Length header broke a delivery, and smaller gaps in tests and messages | `dfaf80c`, `c3276f3` |
| threats-2 | `/docs` and `/redoc` ran a script from a CDN on the app's own address | `c3276f3` (decision 29) |
| threats-3 | the firewall rules of the test OBS allow it, they do not block it | `c3276f3`: the test script counts blocking rules only, and keeps the server off without one. The rules themselves wait for the owner (queue item "2: Clean up after the test runs in Windows Firewall") |
| goals-3 | an import could sign Twitch out | `c3276f3` (decision 27) |
| release-2, release-3 | nobody looked into the wheel, and a trial tag would have been a full release | `c0671a0` (decision 28) |
| release-1, release-4 to release-6 | pages that would be wrong after the first release, or that offered `run.bat` where Windows can block it, and commands that did not run as written | `ffbfeec` |
| goals-1, goals-2, goals-4 to goals-8 | queue steps that could not be followed, a merge order that ends in conflicts, checks with no step, and stale lines in the handoff | `ffbfeec` and the queue |

While the queue was corrected, two of the owner's checks turned out to be possible by script: a `py` launcher with no Python, and a policy that refuses scripts. The first found one more fault, fixed in `1d61ea8`.
