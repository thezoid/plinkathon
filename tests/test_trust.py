# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trust this PC means this PC: the rule that lets a request skip the token."""

import http.client


def testRealServerJudgesEachRequest(startServer, tmp_path):
    # FORWARDED_ALLOW_IPS=* would let uvicorn rewrite the client address from X-Forwarded-For; the server must not.
    process, port = startServer(tmp_path / "data", FORWARDED_ALLOW_IPS="*")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)

    def status(method, path, headers=None):
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        response.read()
        return response.status

    # One kept-open connection: each request is judged on its own.
    assert status("GET", "/api/settings") == 200
    assert status("GET", "/api/settings", {"Host": "other.example"}) == 401
    assert status("GET", "/api/settings", {"X-Forwarded-For": "127.0.0.1"}) == 401
    assert status("POST", "/api/widget/peek?seconds=1", {"Origin": "null"}) == 401
    assert status("GET", "/api/settings") == 200
    connection.close()
