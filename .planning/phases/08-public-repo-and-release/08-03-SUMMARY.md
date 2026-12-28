---
phase: 08-public-repo-and-release
plan: 03
subsystem: release
tags: [privacy, links, gate]
requirements-completed: []
key-files:
  modified: [docs/handoff.md, .planning/HUMAN-QUEUE.md]
completed: 2026-12-28
status: complete
---

# Plan 08-03: the search, the links and the gate

## What the search found

The details are in `docs/handoff.md` under "From phase 8".

* **Secrets:** gitleaks 8.30.1 over the whole history, no leaks. Repeated at the gate.
* **Personal data:** one Windows profile folder name in five old versions of planning notes, on branches that are pushed. It is in no current file. A squash merge keeps it out of `main` (queue item "8: Windows profile name in branch history").
* **The download:** the zip and the wheel of the dry run hold no `data/` folder, no settings, token or queue file and no profile path.
* **Links:** 15 public links opened. One is dead until the guide is on `main`: `https://github.com/thezoid/plinkathon/blob/main/docs/guide/README.md`.

## The gate

Shared with phase 2, at `089cd5b`. The table is in `02-03-SUMMARY.md`.

The release workflow ran again by itself on the pushes that changed it or `packaging/`, the last time as run 52352111833 at `e3de2ef`: build green, `publish` skipped. These runs also check the wheel's files, and cover the fixes of phase 2.

## Not done here

* REL-01 stays open: CI comes with the owner's bundle (queue item "8: GitHub files bundle for the repo root").
* Nothing was tagged, released, merged or pushed to `main`.
