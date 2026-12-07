#!/usr/bin/env python3
"""Transport-only client for the existing Netcup v0.2 work-pass API.

No Lean, Lake, Docker, remote shell, SSH or arbitrary command invocation.
The only subprocess is read-only Git provenance inspection. The API is
loopback-only. The persistent server owns execution and its work receipts.
"""
import argparse
import hashlib
import hmac
import json
import os
import pathlib
import re
import socket
import stat
import subprocess
import sys
import time
import urllib.request

BASE = "http://127.0.0.1:19433"
HOST = "v2202607376101477840"
TOKEN = pathlib.Path("/home/ghrunner/.config/netcup-gpt-endpoint/token")
OLD_PROVIDER = "911540d4d2909ed1a99291b609a07e242167a61a"
PACKET = pathlib.PurePosixPath("relay-candidates/FD-FC-PGRH/TEST000001")
SOURCE_REPO = "randogelist/Finite-Dirichlet-Factorization-Closure-of-GRH"
RID = "FD-FC-PGRH-WORK-0001"
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
FILES = {"ConditionalSpine.lean", "Audit.lean", "lakefile.lean", "lean-toolchain"}
MAX_RESPONSE = 16 * 1024 * 1024
TERMINAL = {"PASS", "FAILED", "TIMEOUT", "REJECTED", "INTERRUPTED"}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(path, obj):
    data = (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()
    path.write_bytes(data)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError("HTTP redirects forbidden")

def call(opener, method, path, token=None, obj=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if obj is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
        need(len(data) <= 1048576, "request too large")
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with opener.open(req, timeout=20) as response:
        raw = response.read(MAX_RESPONSE + 1)
    need(len(raw) <= MAX_RESPONSE, "response too large")
    return raw

def read_token():
    info = TOKEN.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid(), "unsafe token file")
    need(not (info.st_mode & 0o077), "token file must be owner-only")
    token = TOKEN.read_text(encoding="ascii").strip()
    need(len(token) >= 32 and not any(c.isspace() for c in token), "invalid token")
    return token

def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=60).stdout

def check_activation(root, op):
    a = json.loads((root / "relay-control/NETCUP_RELAY_ACTIVATION.json").read_text())
    need(a.get("schema") == "netcup-relay-activation-v1" and a.get("enabled") is True,
         "relay activation disabled")
    p = a.get("adopted_provider_commit")
    need(isinstance(p, str) and HEX40.fullmatch(p) and p != OLD_PROVIDER,
         "relay provider revision has not been adopted")
    need(a.get("downstream_provider_commit") == p and
         a.get("reviewer_verified_provider_sync") is True,
         "reviewed downstream provider sync missing")
    if op != "health":
        for flag in ("worker_isolation_reviewed", "dependency_pins_reviewed",
                     "legacy_full_project_bootstrap_reviewed"):
            need(a.get(flag) is True, "missing gate: " + flag)
        need(a.get("approved_request_id") == RID, "request not approved")
        need(a.get("run_mathlib_cache_get") is False, "cache restore not allowed by this lane")
        need(isinstance(a.get("approved_packet_commit"), str) and
             HEX40.fullmatch(a["approved_packet_commit"]), "invalid approved packet commit")
        need(isinstance(a.get("approved_payload_sha256"), str) and
             HEX64.fullmatch(a["approved_payload_sha256"]), "invalid approved payload digest")
    return a

def check_packet(root, a):
    approved = a["approved_packet_commit"]
    git(root, "merge-base", "--is-ancestor", approved, "HEAD")
    request_rel = (PACKET / "request.json").as_posix()
    request_bytes = (root / request_rel).read_bytes()
    need(hmac.compare_digest(request_bytes, git(root, "show", approved + ":" + request_rel)),
         "request differs from approved commit")
    request = json.loads(request_bytes)
    need(request.get("schema") == "netcup-work-relay-candidate-v1" and
         request.get("enabled") is True and request.get("status") == "AUTHORIZED_FOR_BOOTSTRAP_WORK",
         "candidate request not activated")
    need(request["request_id"] == RID and request["source_repository"] == SOURCE_REPO,
         "request scope mismatch")
    need(request["source_mode"] == "BASE_COMMIT_PLUS_EXACT_OVERLAY" and
         request["mode"] == "FULL_PROJECT_BOOTSTRAP_COMPATIBILITY" and
         request["target"] == "ConditionalSpine", "unsupported work request")
    need(request.get("finalize") is False and request.get("publish") is False and
         request.get("promote_last_good_on_success") is False, "forbidden request operation")
    need(request["expected_toolchain"] == "leanprover/lean4:v4.33.1" and
         request["expected_mathlib_commit"] == "0df444a360eaa60ab8c11dca51a86af692955474",
         "toolchain/dependency mismatch")
    need(HEX40.fullmatch(request["source_commit"]) and HEX40.fullmatch(request["source_tree"]),
         "source pin missing")
    path = root / PACKET / "project"
    need(path.resolve().is_relative_to(root) and not path.is_symlink(), "unsafe packet path")
    entries = list(path.iterdir())
    need({p.name for p in entries} == FILES, "unexpected candidate inventory")
    inventory = {}
    records = []
    for f in sorted(entries):
        need(f.is_file() and not f.is_symlink(), "nonregular candidate member")
        data = f.read_bytes()
        need(len(data) <= 256 * 1024, "oversized candidate member")
        data.decode("utf-8")
        rel = f.relative_to(root).as_posix()
        need(hmac.compare_digest(data, git(root, "show", approved + ":" + rel)),
             "candidate differs from approved commit: " + f.name)
        inventory[f.name] = sha(data)
        records.append({"path": f.name, "sha256": sha(data), "bytes": len(data)})
    digest = sha((json.dumps(records, sort_keys=True, separators=(",", ":")) + "\n").encode())
    need(hmac.compare_digest(digest, a["approved_payload_sha256"]), "approved payload digest mismatch")
    payload = {
        "schema": "netcup-gpt-work-request-v1",
        "request_id": RID,
        "operation": "LEAN_PROJECT_WORK_PASS",
        "payload_path": str(path.resolve()),
        "source_repository": SOURCE_REPO,
        "source_commit": request["source_commit"],
        "source_mode": request["source_mode"],
        "expected_toolchain": request["expected_toolchain"],
        "expected_mathlib_commit": request["expected_mathlib_commit"],
        "build_targets": ["ConditionalSpine"],
        "audit_files": ["Audit.lean"],
        "run_mathlib_cache_get": False,
        "timeout_seconds": 1800,
        "evidence_limit": "NETCUP_WORK_PASS only; conditional overlay; no finalization/publication"
    }
    return request, payload, inventory, digest

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=("health", "submit", "retrieve"))
    args = p.parse_args()
    root = pathlib.Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    need(socket.gethostname() == HOST, "wrong Netcup runner machine")
    need(os.environ.get("GITHUB_ACTIONS") == "true", "not an authorized relay job")
    a = check_activation(root, args.operation)
    out = root / "ci-results" / "netcup-work-relay" / os.environ["GITHUB_RUN_ID"] / os.environ["GITHUB_RUN_ATTEMPT"]
    out.mkdir(parents=True, exist_ok=False)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    health = json.loads(call(opener, "GET", "/v1/health"))
    need(health.get("status") == "OK" and health.get("hostname") == HOST and
         health.get("service_version") == "0.2.0", "wrong or unsupported service")
    policy = health.get("execution_policy", {})
    need(policy.get("host") == "NETCUP_ONLY" and
         policy.get("github_transport_invokes_lean") is False and
         policy.get("classification_ceiling") == "NETCUP_WORK_PASS",
         "execution policy mismatch")
    save(out / "health.json", health)
    summary = {"schema": "netcup-work-relay-transport-receipt-v1",
               "operation": args.operation, "transport_status": "PASS",
               "github_run_id": os.environ["GITHUB_RUN_ID"],
               "relay_commit": os.environ["GITHUB_SHA"],
               "provider_commit": a["adopted_provider_commit"],
               "github_job_lean_execution": "NONE",
               "proof_evidence_promotion": "NONE",
               "classification_ceiling": "TRANSPORT_ONLY"}
    if args.operation != "health":
        request, payload, inventory, digest = check_packet(root, a)
        token = read_token()
        summary.update(request_id=RID, approved_packet_commit=a["approved_packet_commit"],
                       source_commit=request["source_commit"], payload_sha256=digest)
        if args.operation == "submit":
            state = json.loads(call(opener, "POST", "/v1/work-passes", token, payload))
            need(state.get("request_id") == RID, "submission identity mismatch")
            save(out / "submission.json", state)
        state = json.loads(call(opener, "GET", "/v1/work-passes/" + RID, token))
        # The runner can exit with a pending status. The service persists.
        deadline = time.monotonic() + 180
        while state.get("status") not in TERMINAL and time.monotonic() < deadline:
            time.sleep(5)
            state = json.loads(call(opener, "GET", "/v1/work-passes/" + RID, token))
        need(state.get("request_id") == RID, "state identity mismatch")
        save(out / "state.json", state)
        summary["server_reported_status"] = state.get("status", "UNKNOWN")
        if state.get("result_available") is True:
            result = json.loads(call(opener, "GET", "/v1/work-passes/" + RID + "/result", token))
            need(result.get("request_id") == RID, "result identity mismatch")
            save(out / "result.json", result)
            log = call(opener, "GET", "/v1/work-passes/" + RID + "/log", token)
            (out / "combined.log").write_bytes(log)
            if result.get("status") == "PASS":
                need(result.get("classification") == "NETCUP_WORK_PASS" and
                     result.get("source_repository") == SOURCE_REPO and
                     result.get("source_commit") == request["source_commit"] and
                     result.get("source_mode") == request["source_mode"] and
                     result.get("expected_toolchain") == request["expected_toolchain"] and
                     result.get("expected_mathlib_commit") == request["expected_mathlib_commit"] and
                     result.get("hostname") == HOST, "work receipt provenance mismatch")
                need(result.get("combined_log_sha256") == sha(log), "work log hash mismatch")
                need(all(result.get("source_sha256", {}).get(k) == v
                         for k, v in inventory.items()), "work source inventory mismatch")
                summary["server_reported_work_pass_matched_overlay"] = True
    save(out / "transport-receipt.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.SubprocessError, urllib.error.URLError) as e:
        # Error types suffice here; do not echo server-supplied values or secrets.
        print("NETCUP_RELAY_BLOCKED:", type(e).__name__, file=sys.stderr)
        sys.exit(1)
