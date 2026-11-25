#!/usr/bin/env python3
"""Read-only Netcup transport and cache preflight. No compiler invocations."""
import hashlib
import json
import os
import pathlib
import socket
import stat
import subprocess
import sys
import urllib.error
import urllib.request

HOST = "v2202607376101477840"
ROOT = pathlib.Path("/home/ghrunner")
BASE = "http://127.0.0.1:19433"
EXPECTED_PROVIDER = "7cbf7a0c32fca1badf05931879a37c3f8a2b03b4"
EXPECTED_MATHLIB = "0df444a360eaa60ab8c11dca51a86af692955474"
EXPECTED_STATEMENTS_BLOB = "1cd1bce93344065936b2b392b23306254e0785ef"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError("redirect forbidden")

def get(opener, path, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(BASE + path, headers=headers, method="GET")
    with opener.open(request, timeout=10) as response:
        data = response.read(4 * 1024 * 1024 + 1)
    require(len(data) <= 4 * 1024 * 1024, "response too large")
    return json.loads(data)

def git_head(root):
    if not root.is_dir():
        return None
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"}
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            check=True, timeout=10, env=env).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None

def inspect_provider(path):
    source = path / "src/Statements.lean"
    blob = None
    if source.is_file():
        b = source.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
    return {
        "path": str(path),
        "present": path.is_dir(),
        "revision": git_head(path),
        "revision_matches": git_head(path) == EXPECTED_PROVIDER,
        "statements_source_blob": blob,
        "statements_source_matches": blob == EXPECTED_STATEMENTS_BLOB,
        "statements_olean_present": (path / ".lake/build/lib/lean/Statements.olean").is_file(),
        "mathlib_revision": git_head(path / ".lake/packages/mathlib"),
        "mathlib_build_present": (path / ".lake/packages/mathlib/.lake/build/lib/lean/Mathlib.olean").is_file(),
    }

def main():
    require(socket.gethostname() == HOST, "wrong host")
    require(os.environ.get("GITHUB_ACTIONS") == "true", "expected transport runner")
    repo = pathlib.Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    packet = repo / "relay-candidates/FD-FC-PGRH/TEST000001/project"
    out = repo / "ci-results/netcup-relay-health"
    out.mkdir(parents=True, exist_ok=False)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    health = get(opener, "/v1/health")
    require(health.get("hostname") == HOST and health.get("status") == "OK", "service health mismatch")
    policy = health.get("execution_policy", {})
    require(policy.get("host") == "NETCUP_ONLY" and
            policy.get("github_transport_invokes_lean") is False and
            policy.get("classification_ceiling") == "NETCUP_WORK_PASS", "policy mismatch")
    tokenfile = ROOT / ".config/netcup-gpt-endpoint/token"
    meta = tokenfile.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid() and
            not meta.st_mode & 0o077, "token file owner/mode mismatch")
    token = tokenfile.read_text(encoding="ascii").strip()
    require(len(token) >= 32 and not any(c.isspace() for c in token), "token invalid")
    existing = get(opener, "/v1/work-passes/NSEB-ENDPOINTS-WORK-0001", token)
    require(existing.get("request_id") == "NSEB-ENDPOINTS-WORK-0001", "authenticated GET mismatch")
    # Only the known receipt identity and state are exported, never secrets or full logs.
    toolchain = packet / "lean-toolchain"
    lakefile = packet / "lakefile.lean"
    key = hashlib.sha256(toolchain.read_bytes() + b"\0" + lakefile.read_bytes()).hexdigest()
    pkgs = ROOT / "netcup-gpt-endpoint/cache" / key / "packages"
    candidate = inspect_provider(pkgs / "tree")
    mathlib = pkgs / "mathlib"
    known = [inspect_provider(ROOT / ".cache" / name / "riemann-hypothesis")
             for name in ("rh-published-rightzf-premise-free", "rh-published-rightzf-zeta-direct")]
    mathlib_head = git_head(mathlib)
    cache_ready = (candidate["revision_matches"] and candidate["statements_source_matches"]
                   and candidate["statements_olean_present"] and mathlib_head == EXPECTED_MATHLIB
                   and (mathlib / ".lake/build/lib/lean/Mathlib.olean").is_file())
    result = {
        "schema": "netcup-relay-health-preflight-v1",
        "status": "NETCUP_RELAY_HEALTH_PASS",
        "hostname": HOST,
        "service_version": health.get("service_version"),
        "service_pid": health.get("pid"),
        "active_request": health.get("active_request"),
        "queue_depth": health.get("queue_depth"),
        "authenticated_get_verified": True,
        "existing_request": {"id": existing["request_id"], "status": existing.get("status")},
        "github_run_id": os.environ["GITHUB_RUN_ID"],
        "relay_commit": os.environ["GITHUB_SHA"],
        "test_id": "TEST000001",
        "legacy_cache_key": key,
        "legacy_cache_present": pkgs.is_dir(),
        "legacy_mathlib_revision": mathlib_head,
        "legacy_mathlib_root_olean_present": (mathlib / ".lake/build/lib/lean/Mathlib.olean").is_file(),
        "legacy_provider": candidate,
        "legacy_cache_minimum_checks_pass": cache_ready,
        "other_provider_caches": known,
        "expected_provider_revision": EXPECTED_PROVIDER,
        "expected_mathlib_revision": EXPECTED_MATHLIB,
        "proof_request_submitted": False,
        "lean_execution": "NONE",
        "lake_execution": "NONE",
        "docker_execution": "NONE",
        "classification_ceiling": "INFRASTRUCTURE_HEALTH_ONLY",
        "evidence_promotion": "NONE",
        "legacy_api_strict_no_update": False,
    }
    (out / "receipt.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    print("NETCUP_RELAY_HEALTH_PASS")
    print("LEAN_EXECUTION=NONE")

if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, urllib.error.URLError) as exc:
        print("NETCUP_RELAY_HEALTH_BLOCKED:", type(exc).__name__, file=sys.stderr)
        sys.exit(1)
