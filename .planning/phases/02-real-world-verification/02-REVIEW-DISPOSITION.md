---
phase: "02"
review: 02-REVIEW.md
second_review: 25 findings, all fixed
third_review: 15 findings, 14 fixed, 1 accepted
fourth_review: 16 findings, 14 fixed, 2 accepted
last_checks: 10 findings, 8 fixed, 1 accepted, 1 deferred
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

## The third review: 15 findings, in the fixes of the second

| Finding | Severity | Result | Where |
| :-- | :-- | :-- | :-- |
| delivery-1 | warning | fixed | 5e8e43e: half a line at the end of `results.jsonl` no longer hides the next one |
| delivery-2 | info | fixed | 5e8e43e: the landing is in the log, with the names of its outputs, before the queue forgets the ball |
| delivery-3 | warning | fixed | 5e8e43e: changing **Send when** during a fall sends the time once |
| delivery-4 | info | fixed | 5e8e43e: an early output is not sent again when the log could not be written or read |
| delivery-5 | warning | fixed | 5e8e43e: an address that moved is a failed send (decision 30) |
| delivery-6 | info | fixed | 5e8e43e: an early output that was renamed before a restart shows as failed and is not sent again |
| delivery-7 | info | accepted | a mark in `queue.json` that only builds from four hours of this branch wrote is not read. No version that was published has it |
| edges-1 | warning | fixed | cf4e0cc: the run scripts make a broken `.venv` again. The new `tests/checkRunRepair.py` failed 15 of its 24 cases on the scripts from before |
| edges-2 | info | fixed | 5f399ea: the API access tab no longer says that the README lists every endpoint |
| edges-3 | info | fixed | 5f399ea: a Client ID that was never saved does not block the next import |
| edges-4, edges-5 | info | fixed | 82aa43f: three owner steps in the queue did not work as written |
| edges-6, edges-8 | info | fixed | cf4e0cc: `run.ps1` tries `python` when `py` finds none, and starts from a folder with brackets in its name |
| edges-7 | info | fixed | f0942e4: the wheel check compares file names outside ASCII too |

## The fourth review: 16 findings, in the fixes of the third

Seven of the 16 were new faults that the third round had brought in, four of those in the run scripts.

| Finding | Severity | Result | Where |
| :-- | :-- | :-- | :-- |
| delivery-1 | warning | fixed | 82e10e9: lines for `results.jsonl` wait in memory, in order, while the file is in use |
| delivery-2 | info | accepted | an output that gets a new name and another **Send when** in one save while a ball falls (decision 4) |
| delivery-3 | info | accepted in part | 82e10e9 covers the short cases. Both files held from a landing until the stop is named in decision 4 |
| delivery-4 | warning | fixed | 82e10e9: a `queue.json` in use at the start is read later and not overwritten, a damaged one is kept as `queue.broken.json` |
| delivery-5 | warning, new | fixed | 82e10e9: a redirect to another path says so |
| delivery-6 | info | fixed | 82e10e9: a redirect to something that is no address counts as maybe applied |
| delivery-7 | info, new | fixed | 82e10e9: an output that was never asked is not shown as cut off |
| delivery-8 | info | fixed | 82e10e9: tests for the restart rules that had none. Two of the rules were broken on purpose, and a test failed for each |
| scripts-1 | warning, new | fixed | 174f04e: an open lock file keeps a second window out of the first setup |
| scripts-2 | info, new | fixed | 174f04e: an environment made with uv, without pip, is kept |
| scripts-3 | warning, new | fixed | 174f04e: PYTHONHOME is cleared again |
| scripts-4 | warning | fixed | 174f04e: a Python older than 3.10 is refused, also inside `.venv` |
| scripts-5 | info, new | fixed | 174f04e: `run.bat` stops on a network folder, and a linked `.venv` loses only its link |
| scripts-6 | info | fixed | 174f04e: a missing Python and a `.venv` that can't be made have their own messages |
| scripts-7 | info | fixed | 174f04e: a damaged `python.exe` no longer stops `run.ps1` |
| scripts-8 | info, new | fixed | e3de2ef: an emptied Client ID field takes the one from the file |

## The check of the last fixes: 9 findings

Two agents looked only at the three commits that answered the fourth review. The most serious thing they found was new in those commits: without Python, `run.bat` blamed another window.

| Finding | Severity | Result | Where |
| :-- | :-- | :-- | :-- |
| engine-1 | warning, new | fixed | 715779b: a `queue.json` that is read late no longer drops balls again that landed long ago |
| engine-2 | warning, new | fixed in part | 715779b and 089cd5b: waiting balls that can't be saved at the stop are counted in the window. That they are lost is a cost in decision 4 |
| engine-3 | info | accepted | both files held one after the other around a stop (decision 4) |
| engine-4 | info | deferred | a `settings.json` in use at the start stops Plinkathon with a traceback. In the handoff under "Known limitations" |
| scripts-1 | critical, new | fixed | 56954f0: `run.bat` prints the message that fits. `tests/checkRunRepair.py` had no case for a PC without Python, and has one now |
| scripts-2 | warning, new | fixed | 56954f0: a `python` that is a batch file (pyenv) works again |
| scripts-3 | warning, new | fixed | 56954f0: `run.sh` starts with an environment made with uv |
| scripts-4 | info, new | fixed | 56954f0: `run.bat` opened inside the ZIP window says to extract the ZIP |
| scripts-5 | info | fixed | 56954f0: the lock covers the package step too |

One more agent then looked at 56954f0 and 715779b only, and found one thing: the new line at the stop also counted balls that are safe in `queue.json`, so a streamer could have added their time by hand and doubled it. Fixed in 089cd5b with a test, and the agent's own script shows it gone. Nobody reviewed 089cd5b itself, a change of six lines.
