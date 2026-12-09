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

Listens on 127.0.0.1 only, refuses cross-site Origins, requires the API token for writes from other machines and for every GET hook, and signs outgoing requests with HMAC SHA-256 when enabled.
