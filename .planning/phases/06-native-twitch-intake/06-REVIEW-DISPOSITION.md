---
phase: 06
review: 06-REVIEW.md
titles: json
findings:
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "Cancel login or Disconnect with a locked file cancels the login, then returns 500 and leaves the status on \"connecting\""
  - id: IN-01
    severity: info
    disposition: open
    title: "HTTP 409 on subscription create is treated as success, which can hide an unbound subscription"
  - id: IN-02
    severity: info
    disposition: open
    title: "A revocation with any other status is silently ignored"
  - id: IN-03
    severity: info
    disposition: open
    title: "`statusWords` is dead"
  - id: IN-04
    severity: info
    disposition: open
    title: "`Engine.stop()` does not cancel a waiting login task"
  - id: IN-05
    severity: info
    disposition: open
    title: "Two small mis-mappings in the device login"
  - id: IN-06
    severity: info
    disposition: open
    title: "`tokens.json` is written world-readable on POSIX, and a failed write leaves the secret in `tokens.json.tmp`"
  - id: IN-07
    severity: info
    disposition: open
    title: "A failed save sets `error` even when a session is live"
  - id: IN-08
    severity: info
    disposition: open
    title: "A locked `tokens.json` that `load` must discard raises, logs \"was removed\" untruthfully and bypasses `fileStuck`"
---

WR-01 to WR-04 came from the first review and were fixed in f1eb8c9, d6f96ab, daa570b and ed3f30a. WR-05 was fixed in 6577193. The info findings are open and not blocking.
