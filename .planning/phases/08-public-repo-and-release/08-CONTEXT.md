# Phase 8: Public repo and release - Context

**Gathered:** 2026-12-28, autonomous session
**Status:** Ready for planning, with one plan that waits for the owner

## Phase boundary

The repo at `thezoid/plinkathon` is public since 2026-12-08. This phase shows the finished product in the README, proves that nothing private is in the files or the history, and adds a workflow that builds the wheel and the Windows zip and publishes them for a `v*` tag. Merging to main, the owner's `.github` bundle and the first tag are the owner's.

## Assumed in autonomous session

| # | Question | Taken | To reverse |
| :-- | :-- | :-- | :-- |
| D-01 | How is the README clip made? | `tests/checkReadmeMedia.py` records the real overlay on a scratch server with made-up viewers. The odds are changed for the recording so it holds a jackpot, and the README says so | Delete `docs/media` and the script |
| D-02 | Does a release workflow count as recreating the owner's bundle? | No. The bundle holds CI, issue forms, the PR template and Dependabot. `release.yml` is new and the only file added under `.github` | Delete the file |
| D-03 | How does a dry run work before the file is on main? | GitHub offers a manual run only for workflows on the default branch, so the workflow also runs on a push that changes the release parts. Such a run builds, tests and uploads the files to the run, and the publish job is skipped. It stays useful after the merge, because it tests changes to the build | Remove the `branches` and `paths` lines |
| D-04 | What can publish? | Only a pushed tag `v*` that equals `plinkathon.__version__`. The publish job alone gets write access | None needed |
| D-05 | How are the files signed for? | `SHA256SUMS.txt` in the release and a GitHub build provenance attestation. The exe itself stays unsigned (owner's queue item "Signing after v1") | Remove the attest step |
| D-06 | Which actions? | GitHub's own five, pinned to a commit | Edit the pins |
| D-07 | Release notes | GitHub's generated list of changes, after a fixed text on how to check the download | Edit `packaging/releaseNotes.md` |
| D-08 | The history | Five old planning notes hold a Windows profile folder name. Changing pushed history needs the owner's yes, so it stays in the queue | None needed |

## Facts looked up on 2026-12-28

* Secret scanning and push protection are on. No tag and no release exists. Every commit uses the noreply address.
* gitleaks 8.30.1 over all refs, 372 commits: no leaks.
* A search of all 1081 text files in every branch's history found no real name, no personal or work email and no employer name. The five notes in D-08 are the only private strings.
* Python 3.13.13 for Windows x64 is in the runner's Python list, which `packaging/build.ps1` needs exactly.

## Waits for the owner

`plinkathon-github-files.zip`, the merge to main, the first tag, and the profile name in the history. Criteria 3 and the second half of 4 cannot finish without them.
