---
phase: 08-public-repo-and-release
verified: 2026-12-28
status: human_needed
score: 1/4 success criteria verified, 3 partly, the rest waits for the owner
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Put the GitHub files bundle in place (queue item '8: GitHub files bundle for the repo root')"
    expected: "CI passes on Windows and Ubuntu"
    why_human: "Only the owner has the bundle, and the plan says not to write it again from memory"
  - test: "Merge to main (queue item 'Release: one pull request to main')"
    expected: "One commit on main, and the guide link opens"
    why_human: "A merge to main needs the owner's yes"
  - test: "The first release (queue item '8: The first release')"
    expected: "The release page has the wheel, the zip and the checksums, and gh attestation verify succeeds"
    why_human: "Publishing needs the owner's yes"
---

# Phase 8: Public repo and release, Verification Report

**Phase Goal:** The project is public at `thezoid/plinkathon` with passing CI, a tag-triggered release that ships the wheel and the Windows zip, and a README that shows what the finished product looks like
**Verified:** 2026-12-28, code at `089cd5b`
**Status:** human_needed

Plans 08-01 to 08-03 are done. Plan 08-04 is the owner's part, and the goal is not reached without it: there is no CI and no release yet.

## Roadmap success criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | The README shows the overlay and the dashboard, explains the Windows warning and how to check the zip | VERIFIED | `docs/media/overlay.gif` and `docs/media/dashboard.png`, both made by `tests/checkReadmeMedia.py`, and the section "Check the Windows download". There is no published checksum to check against until the first release |
| 2 | No names, emails, profile paths or secrets in files or history, links right, no `data/` in the zip | PARTLY | Everything but one Windows profile folder name in old planning notes on pushed branches |
| 3 | CI from the bundle, secret scanning and push protection, links resolve | PARTLY | Scanning and protection are on. No CI. One link waits for the merge |
| 4 | A dry run builds, starts the exe and uploads without publishing, and a tag publishes | PARTLY | The dry run half: run 52352111833 at `e3de2ef`, `publish` skipped. The publish half has never run |

## Requirements

| Requirement | Status |
|-------------|--------|
| REL-01 | open: CI and the merge |
| REL-03 | open: the first tag |
| REL-05 | met. What the real warning window looks like is in the owner's third-party walk |
