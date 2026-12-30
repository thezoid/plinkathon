# Security

Please report vulnerabilities privately through GitHub: **Security > Report a vulnerability** on https://github.com/thezoid/plinkathon. Don't open a public issue.

Include what you found, how to reproduce it and the version (`/api/health`). You'll get an acknowledgement within a week.

## What's in scope

Plinkathon runs on a streamer's PC and is built to be safe on that PC by default. Especially interesting:

* Anything that lets a web page, a chat message or a viewer name trigger events, change settings or read secrets
* Template injection or escaping bugs in outputs (a crafted user name breaking a JSON body or URL)
* Path traversal through theme files
* Secrets showing up in `/ws`, `/api/public`, exports or logs

## Defaults worth knowing

Listens on 127.0.0.1 only, refuses cross-site Origins, requires the API token for every GET hook, and signs outgoing requests with HMAC SHA-256 when enabled.

Writes skip the token only when they come from this PC: a loopback client address, a Host of `127.0.0.1`, `localhost` or `[::1]`, no forwarded or proxy header, and no `Origin: null`. Anything else needs the token, including most requests through a tunnel or proxy.

Known gap: a tunnel that sends `localhost` as the host and adds none of those headers looks the same as this PC, so the token is skipped. Plinkathon can't tell it apart. Turn **Trust this PC** off before you use a tunnel or proxy.
