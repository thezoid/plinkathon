---
phase: "08"
slug: "public-repo-and-release"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-28"
---

# Phase 8: Validation Strategy

> Which check would notice if a result of this phase broke again.

| Requirement | Automated | Only a person |
|-------------|-----------|---------------|
| REL-01 no secrets, no personal data, links | gitleaks by hand and GitHub's push protection. `test_guide.py` checks home paths and links inside the repo. The search of the history for names is a one-time check | CI from the bundle, the merge |
| REL-03 release workflow | `tests/test_release.py` (publish condition, permissions, pins, no names in scripts), and a dry run on each push that changes the release parts | the first tag |
| REL-05 README media | `tests/checkReadmeMedia.py` makes both files again and fails when something private is on the page | whether the clip looks good |

**Known blind spots:** no test opens the public links. The publish job cannot be tried without a tag. The wheel is compared with the package folder and never started by the workflow.

**Approval:** validated on 2026-12-28 by the autonomous session
