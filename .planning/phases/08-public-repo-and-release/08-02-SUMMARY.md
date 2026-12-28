---
phase: 08-public-repo-and-release
plan: 02
subsystem: release
requirements-completed: []
key-files:
  created: [.github/workflows/release.yml, packaging/releaseNotes.md, tests/test_release.py]
  modified: [packaging/build.ps1]
completed: 2026-12-28
---

# Plan 08-02: the release workflow and its dry run

A push that changes the release parts builds the zip and the wheel on a GitHub machine, tests the zip, and publishes nothing. The wheel is compared with the package folder (since `c0671a0`) and not started, and pytest is not part of it. A pushed tag `v*` that equals `plinkathon.__version__` runs the same build and then publishes.

## What was built

* `.github/workflows/release.yml`: the `build` job (Windows Server 2025, Python 3.13.13) runs `packaging/smokeTest.ps1 -Build`, builds the wheel with the pinned build tools, refuses a changed tree, writes `SHA256SUMS.txt` for both files and uploads them to the run. The `publish` job checks the sums again, attests the files and makes the release. It runs only for a pushed tag and is the only job with write access.
* `packaging/releaseNotes.md`: how to check the download and what the Windows warning means. GitHub adds the list of changes below it.
* Since `c0671a0` a tag that is more than `vN.N.N` becomes a prerelease.
* `tests/test_release.py`: 4 tests that fail when the publish condition, the permissions or a pin changes.
* `packaging/build.ps1` now names its file `SHA256SUMS.txt`, so it opens with a double-click.

## Checks

* Run 52254836798 at `38446c2`: failed. The zip, the smoke test and the wheel were fine, and the checksum step found a third file, the `SHA256SUMS` that `build.ps1` already wrote. Fixed in `5fb58b8`.
* Run 52257051011 at `5fb58b8`: green, `publish` skipped. The files were downloaded and match `SHA256SUMS.txt`. The zip (136 entries) and the wheel (61) hold no `data/` folder, no settings or token file and no profile path, and `SOURCE.txt` names the commit and a clean tree.
* The smoke test's 63 checks were all ok on the GitHub machine in both runs.
* After both runs: no release and no tag in the repo.

## Assumptions

* The workflow is not part of the owner's bundle, which holds CI, issue forms, the PR template and Dependabot. To reverse: delete the file.
* A dry run starts by itself on a push that changes `packaging/`, `pyproject.toml` or the workflow. To reverse: remove `branches` and `paths`.

## Not verified

* The `publish` job. It needs a tag, which is the owner's to approve: the attestation, the release page and `gh attestation verify` are unproven until then.
