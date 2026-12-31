---
phase: 08-public-repo-and-release
plan: 01
subsystem: docs
requirements-completed: [REL-05]
key-files:
  created: [tests/checkReadmeMedia.py, docs/media/overlay.gif, docs/media/dashboard.png]
  modified: [README.md, docs/guide/01-install.md]
completed: 2026-12-28
---

# Plan 08-01: README media and the download text

The README shows the overlay in motion and the dashboard, and says how to check the Windows zip before starting it.

## What was built

* `tests/checkReadmeMedia.py` starts a scratch server, sends three events with made-up names and records the real overlay: entrance, three balls, a jackpot and the exit. It makes a 480 px GIF of 1.3 MB and a dashboard picture that is masked and searched like the guide's pictures.
* README: the clip under the introduction, the picture in Quick start, and a part named *Check the Windows download* with the `Get-FileHash` command. Guide page 01 links to it.

## Checks

* `python tests/checkReadmeMedia.py`: all checks passed. The clip was also looked at as a contact sheet, and the picture by eye.
* `tests/test_guide.py`: 6 passed.
* The `Get-FileHash` command was run in Windows PowerShell 5.1.26100.9818 and in PowerShell 7 on a stand-in file with a release-like name.

## Assumptions

* The odds, the ball spacing and the jackpot zoom were changed for the clip, because a 5x is about 1 ball in 128 with the default slots. The README says so. To reverse: change `show` and `runChecks` in the script and run it again.
* ffmpeg and Playwright are needed only by the person who makes the media again. Neither is a project dependency.

## Not verified

* The *Windows protected your PC* window itself. It appears only for a file that came from the web, so it waits for the first release.
