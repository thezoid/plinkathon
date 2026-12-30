---
phase: "08"
slug: public-repo-and-release
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-28"
---

# Phase 8: Security

Per-phase security contract for the release workflow and the public repo. Checked at ASVS L1. Blocking on high.

Register source: T-08-01 to T-08-04 from 08-02-PLAN.md. A security reviewer checked them at `1a450a4` and named T-08-05 to T-08-11. The places below are those of `c0671a0`.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| A push or a tag to a job with write access | Whoever can start the publish job can publish in the project's name |
| Actions and packages to the build | Their code runs in the job that makes the download |
| The release page to a streamer's PC | People run an unsigned exe |
| Branch history to the public | Every pushed commit can be read by anyone |

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Evidence | Status |
|-----------|----------|-----------|----------|-------------|----------|--------|
| T-08-01 | Elevation of privilege | write access from a fork or a branch | high | mitigate | `release.yml:17` reads only, `:70` lets the publish job run for a pushed tag alone, `:73` gives it the write scopes. No pull request trigger. `test_release.py:14` and `:23`. Dry run: publish skipped, token read only | closed |
| T-08-02 | Tampering | an action's tag is moved to other code | high | mitigate | Every `uses:` names a commit, and each equals its release tag on GitHub. `test_release.py:30` | closed |
| T-08-03 | Tampering | a tag or branch name runs as a command | high | mitigate | Names reach scripts as environment variables only, `release.yml:39`, `:97` and `:98`. `test_release.py:35` | closed |
| T-08-04 | Repudiation | a zip built from a changed tree | medium | mitigate | `release.yml:55` stops on any change, and `SOURCE.txt` names the commit and a clean tree | closed |
| T-08-05 | Information disclosure | secrets or personal data in the public history or the download | high | mitigate | gitleaks over the history: no leaks. Every commit uses the noreply address. The zip and the wheel hold no settings, token or queue file and no private path. One Windows profile folder name is in old planning notes on pushed branches, see below | closed |
| T-08-06 | Spoofing | a swapped or fake download | medium | mitigate | Checksums and attestation for both files, and the notes and the README say how to check them. The checksum file sits beside the zip, so only the attestation helps against someone who can edit the release | closed |
| T-08-07 | Tampering | a changed package from PyPI in the zip | medium | mitigate | `packaging/requirements.lock` pins all 32 packages, installed with `--no-deps` and `pip check`. AR-01 for what is left | closed |
| T-08-08 | Elevation of privilege | a release tag from someone else, or from a commit outside main | medium | accept | AR-02 | closed |
| T-08-09 | Tampering | files change between the build job and the publish job | low | mitigate | `release.yml:87` checks the sums before anything is attested. This catches damage. Only this run can write the files | closed |
| T-08-10 | Information disclosure | a vulnerability is reported in public | low | mitigate | `SECURITY.md` asks for a private report, and private reporting is on at GitHub | closed |
| T-08-11 | Tampering | a reader is waved past the Windows warning | medium | mitigate | The notes and the README allow *Run anyway* only after the value matched. No page asks anyone to turn a protection off | closed |

## Accepted Risks

Accepted by the autonomous session, not yet confirmed by the owner.

| ID | Threat | Why accepted |
|----|--------|--------------|
| AR-01 | T-08-07 | The lock has versions and no hashes, so a file added later to a pinned version would be taken. Hashes for 32 packages are a later step |
| AR-02 | T-08-08 | The repo has one person with write access, and a tag has to equal the version in the code. Look at it again when a second person gets write access |

## Left for the owner

* The Windows profile folder name in five old notes on pushed branches (queue item "8: Windows profile name in branch history"). A squash merge keeps it out of `main`.

## Not run

The publish job, the attestation and `gh attestation verify`. They need a tag, which is the owner's to approve.
