#!/usr/bin/env python3
"""Client for the existing Netcup loopback API. No Lean/Lake or SSH invocation."""
import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{2,127}\Z")
HOST = "v2202607376101477840"
BASE = "http://127.0.0.1:19433"
MAX_RESPONSE = 16 * 1024 * 1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("HTTP redirects forbidden")

def call(opener, method, path, token=None, payload=None):
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = "Bearer " + token
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, separators=(",", ":")).encode()
        if len(data) > 1048576:
            raise ValueError("request exceeds API limit")
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with opener.open(request, timeout=15) as response:
        raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError("response exceeds limit")
        return raw

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--token-file", type=pathlib.Path)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("health")
    for name in ("status", "result", "log"):
        sub.add_parser(name).add_argument("request_id")
    submit = sub.add_parser("submit")
    submit.add_argument("request", type=pathlib.Path)
    submit.add_argument("--authorize-work-pass", action="store_true")
    a = p.parse_args()
    # Disable ambient HTTP proxy credentials; this client is loopback-only.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    health = json.loads(call(opener, "GET", "/v1/health"))
    if health.get("status") != "OK" or health.get("hostname") != HOST:
        raise RuntimeError("Netcup health/host mismatch")
    policy = health.get("execution_policy", {})
    if policy.get("host") != "NETCUP_ONLY" or policy.get("github_transport_invokes_lean") is not False:
        raise RuntimeError("Netcup execution-policy mismatch")
    if a.command == "health":
        print(json.dumps(health, indent=2, sort_keys=True))
        return
    if not a.token_file:
        raise ValueError("--token-file required; keep the token outside Git")
    token = a.token_file.read_text(encoding="utf-8").strip()
    if len(token) < 32 or any(c.isspace() for c in token):
        raise ValueError("invalid token file")
    if a.command == "submit":
        if not a.authorize_work_pass:
            raise ValueError("explicit --authorize-work-pass required")
        request = json.loads(a.request.read_text(encoding="utf-8"))
        if request.get("schema") != "netcup-gpt-work-request-v1" or request.get("operation") != "LEAN_PROJECT_WORK_PASS":
            raise ValueError("unsupported request schema/operation")
        if not ID.fullmatch(str(request.get("request_id", ""))):
            raise ValueError("invalid request ID")
        path = pathlib.PurePosixPath(str(request.get("payload_path", "")))
        if not path.is_absolute() or ".." in path.parts:
            raise ValueError("request needs an already-staged Netcup payload path")
        print(call(opener, "POST", "/v1/work-passes", token, request).decode())
        return
    if not ID.fullmatch(a.request_id):
        raise ValueError("invalid request ID")
    suffix = {"status": "", "result": "/result", "log": "/log"}[a.command]
    sys.stdout.buffer.write(call(opener, "GET", "/v1/work-passes/" + a.request_id + suffix, token))

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as e:
        # Do not print headers or credentials.
        print("NETCUP_DIRECT_CLIENT_BLOCKED:", type(e).__name__, str(e), file=sys.stderr)
        sys.exit(1)
