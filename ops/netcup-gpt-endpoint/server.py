#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import pathlib
import queue
import re
import shutil
import signal
import socket
import subprocess
import threading
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import unquote, urlparse

VERSION = "0.2.0"
REQUEST_SCHEMA = "netcup-gpt-work-request-v1"
RESULT_SCHEMA = "netcup-gpt-work-result-v1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$")
TARGET_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,255}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
MAX_BODY = 1_048_576
MAX_PAYLOAD = 64 * 1024 * 1024


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def write_json(path: pathlib.Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: pathlib.Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON object required: {path}")
    return value


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def under(path: pathlib.Path, roots: list[pathlib.Path]) -> bool:
    resolved = path.resolve(strict=True)
    for root in roots:
        try:
            resolved.relative_to(root.resolve(strict=True))
            return True
        except ValueError:
            pass
    return False


def fingerprint(root: pathlib.Path) -> tuple[int, str]:
    total = 0
    h = hashlib.sha256()
    for item in sorted(root.rglob("*")):
        if item.is_symlink():
            raise ValueError(f"symlink forbidden: {item}")
        if not item.is_file():
            continue
        rel = item.relative_to(root).as_posix().encode()
        total += item.stat().st_size
        if total > MAX_PAYLOAD:
            raise ValueError("payload too large")
        h.update(len(rel).to_bytes(8, "big"))
        h.update(rel)
        with item.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    return total, h.hexdigest()


def safe_rel(value: str, suffix: str | None = None) -> pathlib.PurePosixPath:
    p = pathlib.PurePosixPath(value)
    if p.is_absolute() or not p.parts or any(x in {"", ".", ".."} for x in p.parts):
        raise ValueError(f"unsafe relative path: {value!r}")
    if suffix and p.suffix != suffix:
        raise ValueError(f"expected {suffix}: {value!r}")
    return p


class Gateway:
    def __init__(self, root: pathlib.Path, token_file: pathlib.Path,
                 allowed_roots: list[pathlib.Path], max_timeout: int) -> None:
        self.root = root
        self.token = token_file.read_text(encoding="utf-8").strip()
        if len(self.token) < 32:
            raise RuntimeError("missing/short token")
        self.allowed_roots = allowed_roots
        self.max_timeout = max_timeout
        self.requests = root / "requests"
        self.work = root / "work"
        self.results = root / "results"
        self.cache = root / "cache"
        for d in (root, self.requests, self.work, self.results, self.cache):
            d.mkdir(parents=True, exist_ok=True)
        self.q: queue.Queue[str] = queue.Queue()
        self.lock = threading.RLock()
        self.active: str | None = None
        self._recover()
        threading.Thread(target=self._loop, daemon=True, name="netcup-lean-worker").start()

    def auth(self, header: str | None) -> bool:
        return bool(header and header.startswith("Bearer ") and
                    hmac.compare_digest(header[7:], self.token))

    def health(self) -> dict[str, Any]:
        return {
            "schema": "netcup-gpt-health-v1",
            "status": "OK",
            "service_version": VERSION,
            "hostname": socket.gethostname(),
            "pid": os.getpid(),
            "root": str(self.root),
            "queue_depth": self.q.qsize(),
            "active_request": self.active,
            "executables": {k: shutil.which(k) for k in ("python3", "elan", "lake", "lean", "git")},
            "execution_policy": {
                "host": "NETCUP_ONLY",
                "github_transport_invokes_lean": False,
                "classification_ceiling": "NETCUP_WORK_PASS",
            },
            "time_utc": now(),
        }

    def req_dir(self, rid: str) -> pathlib.Path:
        return self.requests / rid

    def res_dir(self, rid: str) -> pathlib.Path:
        return self.results / rid

    def state(self, rid: str) -> dict[str, Any] | None:
        if not ID_RE.fullmatch(rid):
            return None
        p = self.req_dir(rid) / "state.json"
        return read_json(p) if p.exists() else None

    def result(self, rid: str) -> dict[str, Any] | None:
        p = self.res_dir(rid) / "result.json"
        return read_json(p) if p.exists() else None

    def log_path(self, rid: str) -> pathlib.Path | None:
        p = self.res_dir(rid) / "combined.log"
        return p if p.exists() else None

    def submit(self, raw: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        try:
            req = self._validate(raw)
        except Exception as e:
            return HTTPStatus.BAD_REQUEST, {"schema": "netcup-gpt-error-v1", "error": "INVALID_REQUEST", "detail": str(e)}
        rid = req["request_id"]
        request_hash = hashlib.sha256(json.dumps(
            {k: v for k, v in req.items() if k != "payload_path"},
            sort_keys=True, separators=(",", ":")
        ).encode()).hexdigest()
        with self.lock:
            old = self.state(rid)
            if old:
                if old.get("request_hash") != request_hash:
                    return HTTPStatus.CONFLICT, {"error": "REQUEST_ID_REUSE"}
                return HTTPStatus.OK, old
            rd = self.req_dir(rid)
            rd.mkdir(parents=True)
            payload = rd / "payload"
            shutil.copytree(pathlib.Path(req["payload_path"]), payload)
            req["payload_path"] = str(payload)
            write_json(rd / "request.json", req)
            state = {
                "schema": "netcup-gpt-work-state-v1",
                "request_id": rid,
                "request_hash": request_hash,
                "status": "QUEUED",
                "classification": "SOURCE_CANDIDATE",
                "submitted_utc": now(),
                "updated_utc": now(),
                "result_available": False,
            }
            write_json(rd / "state.json", state)
            self.q.put(rid)
            return HTTPStatus.ACCEPTED, state

    def _validate(self, raw: dict[str, Any]) -> dict[str, Any]:
        allowed = {"schema", "request_id", "operation", "payload_path", "source_repository",
                   "source_commit", "source_mode", "expected_toolchain", "expected_mathlib_commit",
                   "build_targets", "audit_files", "run_mathlib_cache_get", "timeout_seconds",
                   "evidence_limit"}
        extra = set(raw) - allowed
        if extra:
            raise ValueError(f"unknown fields: {sorted(extra)}")
        if raw.get("schema") != REQUEST_SCHEMA or raw.get("operation") != "LEAN_PROJECT_WORK_PASS":
            raise ValueError("schema/operation mismatch")
        rid = raw.get("request_id")
        if not isinstance(rid, str) or not ID_RE.fullmatch(rid):
            raise ValueError("invalid request_id")
        payload = pathlib.Path(str(raw.get("payload_path", "")))
        if not payload.is_absolute() or not payload.is_dir() or not under(payload, self.allowed_roots):
            raise ValueError("payload_path outside allowed roots")
        payload_size, payload_hash = fingerprint(payload)
        toolchain = raw.get("expected_toolchain")
        if not isinstance(toolchain, str) or not toolchain.startswith("leanprover/lean4:v"):
            raise ValueError("invalid toolchain")
        if (payload / "lean-toolchain").read_text().strip() != toolchain:
            raise ValueError("toolchain mismatch")
        mathlib = raw.get("expected_mathlib_commit")
        if not isinstance(mathlib, str) or not HEX40_RE.fullmatch(mathlib):
            raise ValueError("invalid mathlib commit")
        if mathlib not in (payload / "lakefile.lean").read_text():
            raise ValueError("mathlib pin mismatch")
        targets = raw.get("build_targets")
        if not isinstance(targets, list) or not targets or len(targets) > 20 or any(
            not isinstance(t, str) or not TARGET_RE.fullmatch(t) for t in targets):
            raise ValueError("invalid build targets")
        audits = raw.get("audit_files")
        if not isinstance(audits, list) or not audits or len(audits) > 20:
            raise ValueError("invalid audit files")
        audit_norm: list[str] = []
        for a in audits:
            if not isinstance(a, str):
                raise ValueError("audit path must be string")
            rel = safe_rel(a, ".lean")
            if not payload.joinpath(*rel.parts).is_file():
                raise ValueError(f"missing audit file: {a}")
            audit_norm.append(rel.as_posix())
        source_repo = raw.get("source_repository")
        source_commit = raw.get("source_commit")
        source_mode = raw.get("source_mode", "EXACT_COMMIT")
        if not isinstance(source_repo, str) or not source_repo.startswith("randogelist/"):
            raise ValueError("invalid source repository")
        if not isinstance(source_commit, str) or not HEX40_RE.fullmatch(source_commit):
            raise ValueError("invalid source commit")
        if source_mode not in {"EXACT_COMMIT", "BASE_COMMIT_PLUS_EXACT_OVERLAY"}:
            raise ValueError("invalid source mode")
        timeout = raw.get("timeout_seconds", 7200)
        if not isinstance(timeout, int) or timeout < 60 or timeout > self.max_timeout:
            raise ValueError("invalid timeout")
        return {
            "schema": REQUEST_SCHEMA,
            "request_id": rid,
            "operation": "LEAN_PROJECT_WORK_PASS",
            "payload_path": str(payload.resolve()),
            "payload_size_bytes": payload_size,
            "payload_sha256": payload_hash,
            "source_repository": source_repo,
            "source_commit": source_commit,
            "source_mode": source_mode,
            "expected_toolchain": toolchain,
            "expected_mathlib_commit": mathlib,
            "build_targets": targets,
            "audit_files": audit_norm,
            "run_mathlib_cache_get": bool(raw.get("run_mathlib_cache_get", True)),
            "timeout_seconds": timeout,
            "evidence_limit": str(raw.get("evidence_limit", "NETCUP_WORK_PASS only")),
        }

    def _recover(self) -> None:
        for p in self.requests.glob("*/state.json"):
            try:
                s = read_json(p)
                if s.get("status") in {"QUEUED", "RUNNING"}:
                    s.update(status="INTERRUPTED", classification="NETCUP_WORK_FAILED",
                             updated_utc=now(), result_available=False)
                    write_json(p, s)
            except Exception:
                pass

    def _set_state(self, rid: str, **changes: Any) -> None:
        with self.lock:
            p = self.req_dir(rid) / "state.json"
            s = read_json(p)
            s.update(changes)
            s["updated_utc"] = now()
            write_json(p, s)

    def _loop(self) -> None:
        while True:
            rid = self.q.get()
            try:
                self.active = rid
                self._run(rid)
            except Exception as e:
                out = self.res_dir(rid)
                out.mkdir(parents=True, exist_ok=True)
                with (out / "combined.log").open("a", encoding="utf-8") as log:
                    log.write(f"\nINTERNAL_FAILURE: {type(e).__name__}: {e}\n")
                write_json(out / "result.json", {
                    "schema": RESULT_SCHEMA, "request_id": rid, "status": "FAILED",
                    "classification": "NETCUP_WORK_FAILED", "failure_kind": "INTERNAL_FAILURE",
                    "detail": f"{type(e).__name__}: {e}", "completed_utc": now(),
                })
                try:
                    self._set_state(rid, status="FAILED", classification="NETCUP_WORK_FAILED",
                                    result_available=True)
                except Exception:
                    pass
            finally:
                self.active = None
                self.q.task_done()

    def _run(self, rid: str) -> None:
        req = read_json(self.req_dir(rid) / "request.json")
        out = self.res_dir(rid)
        out.mkdir(parents=True, exist_ok=True)
        log_path = out / "combined.log"
        self._set_state(rid, status="RUNNING", started_utc=now())
        project = self.work / rid / "project"
        if project.parent.exists():
            shutil.rmtree(project.parent)
        shutil.copytree(pathlib.Path(req["payload_path"]), project)
        cache_key = hashlib.sha256((project / "lean-toolchain").read_bytes() + b"\0" +
                                   (project / "lakefile.lean").read_bytes()).hexdigest()
        packages = self.cache / cache_key / "packages"
        packages.mkdir(parents=True, exist_ok=True)
        lake_dir = project / ".lake"
        lake_dir.mkdir(exist_ok=True)
        link = lake_dir / "packages"
        if link.exists() or link.is_symlink():
            if not (link.is_symlink() and link.resolve() == packages.resolve()):
                raise RuntimeError("incompatible .lake/packages")
        else:
            link.symlink_to(packages, target_is_directory=True)
        home = pathlib.Path.home()
        env = os.environ.copy()
        env.update({
            "HOME": str(home), "ELAN_HOME": str(home / ".elan"),
            "XDG_CACHE_HOME": str(home / ".cache"),
            "PATH": f"{home / '.elan' / 'bin'}:/usr/local/bin:/usr/bin:/bin",
            "NETCUP_GPT_REQUEST_ID": rid,
        })
        commands: list[tuple[str, list[str], bool]] = [
            ("elan-show", ["elan", "show"], True),
            ("lake-version", ["lake", "--version"], True),
            ("lean-version", ["lake", "env", "lean", "--version"], True),
            ("lake-update", ["lake", "update"], True),
        ]
        if req["run_mathlib_cache_get"]:
            commands.append(("mathlib-cache-get", ["lake", "exe", "cache", "get"], False))
        commands += [(f"build-{t}", ["lake", "build", t], True) for t in req["build_targets"]]
        commands += [(f"audit-{pathlib.PurePosixPath(a).stem}", ["lake", "env", "lean", a], True)
                     for a in req["audit_files"]]
        start = time.monotonic()
        deadline = start + req["timeout_seconds"]
        records: list[dict[str, Any]] = []
        status = "PASS"
        failure: str | None = None
        with log_path.open("w", encoding="utf-8", buffering=1) as log:
            log.write(f"NETCUP_GPT_WORK_PASS request_id={rid}\n")
            log.write(f"hostname={socket.gethostname()}\n")
            log.write("github_transport_invokes_lean=false\nlean_execution_host=NETCUP_SERVICE\n")
            for name, argv, required in commands:
                remaining = int(deadline - time.monotonic())
                if remaining <= 0:
                    status, failure = "TIMEOUT", "REQUEST_TIMEOUT"
                    break
                log.write(f"\n===== {name} =====\n+ {' '.join(argv)}\n")
                command_start = time.monotonic()
                try:
                    p = subprocess.Popen(argv, cwd=project, env=env, stdout=log,
                                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
                    try:
                        rc = p.wait(timeout=remaining)
                    except subprocess.TimeoutExpired:
                        os.killpg(p.pid, signal.SIGTERM)
                        try:
                            p.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            os.killpg(p.pid, signal.SIGKILL)
                            p.wait(timeout=10)
                        rc, status, failure = 124, "TIMEOUT", f"COMMAND_TIMEOUT:{name}"
                except FileNotFoundError:
                    rc = 127
                    log.write(f"executable not found: {argv[0]}\n")
                elapsed = round(time.monotonic() - command_start, 3)
                records.append({"name": name, "argv": argv, "required": required,
                                "returncode": rc, "elapsed_seconds": elapsed})
                log.write(f"returncode={rc} elapsed_seconds={elapsed}\n")
                if rc and required:
                    if status != "TIMEOUT":
                        status, failure = "FAILED", f"COMMAND_FAILED:{name}"
                    break
                if rc and not required:
                    log.write("NONFATAL_COMMAND_FAILURE=true\n")
            log.write(f"\nNETCUP_GPT_WORK_PASS={status}\n")
        sources = {p.relative_to(project).as_posix(): sha256_file(p)
                   for p in sorted(project.rglob("*"))
                   if p.is_file() and ".lake" not in p.parts}
        manifest = project / "lake-manifest.json"
        result = {
            "schema": RESULT_SCHEMA,
            "request_id": rid,
            "status": status,
            "classification": "NETCUP_WORK_PASS" if status == "PASS" else "NETCUP_WORK_FAILED",
            "failure_kind": failure,
            "source_repository": req["source_repository"],
            "source_commit": req["source_commit"],
            "source_mode": req["source_mode"],
            "expected_toolchain": req["expected_toolchain"],
            "expected_mathlib_commit": req["expected_mathlib_commit"],
            "hostname": socket.gethostname(),
            "service_version": VERSION,
            "cache_key": cache_key,
            "commands": records,
            "source_sha256": sources,
            "lake_manifest_sha256": sha256_file(manifest) if manifest.exists() else None,
            "combined_log_sha256": sha256_file(log_path),
            "completed_utc": now(),
            "elapsed_seconds": round(time.monotonic() - start, 3),
            "evidence_limit": req["evidence_limit"],
            "non_implications": [
                "NETCUP_WORK_PASS != NETCUP_FINAL_PASS",
                "NETCUP_WORK_PASS != CI_PUBLISHED_BINARY",
                "PREPARED_CODE != VERIFIED_PROOF",
            ],
        }
        write_json(out / "result.json", result)
        if manifest.exists():
            shutil.copy2(manifest, out / "lake-manifest.json")
        self._set_state(rid, status=status, classification=result["classification"],
                        result_available=True, completed_utc=result["completed_utc"])


class Handler(BaseHTTPRequestHandler):
    server_version = "NetcupGPTGateway/0.2"

    @property
    def g(self) -> Gateway:
        return self.server.gateway  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"{self.address_string()} - {fmt % args}", flush=True)

    def send_json(self, code: int, value: dict[str, Any]) -> None:
        data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_text(self, code: int, data: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def require_auth(self) -> bool:
        if self.g.auth(self.headers.get("Authorization")):
            return True
        self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "UNAUTHORIZED"})
        return False

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path == "/v1/health":
            self.send_json(HTTPStatus.OK, self.g.health())
            return
        if path == "/openapi.json":
            self.send_json(HTTPStatus.OK, read_json(pathlib.Path(__file__).with_name("openapi.json")))
            return
        if not self.require_auth():
            return
        m = re.fullmatch(r"/v1/work-passes/([A-Za-z0-9][A-Za-z0-9._-]{2,127})", path)
        if m:
            state = self.g.state(m.group(1))
            if not state:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "NOT_FOUND"})
            else:
                result = self.g.result(m.group(1))
                if result:
                    state = dict(state, result=result)
                self.send_json(HTTPStatus.OK, state)
            return
        m = re.fullmatch(r"/v1/work-passes/([A-Za-z0-9][A-Za-z0-9._-]{2,127})/(result|log)", path)
        if m:
            rid, kind = m.groups()
            if kind == "result":
                result = self.g.result(rid)
                self.send_json(HTTPStatus.OK, result) if result else self.send_json(HTTPStatus.NOT_FOUND, {"error": "RESULT_NOT_FOUND"})
            else:
                p = self.g.log_path(rid)
                self.send_text(HTTPStatus.OK, p.read_bytes()) if p else self.send_json(HTTPStatus.NOT_FOUND, {"error": "LOG_NOT_FOUND"})
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "NOT_FOUND"})

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/v1/work-passes":
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "NOT_FOUND"})
            return
        if not self.require_auth():
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "INVALID_CONTENT_LENGTH"})
            return
        if length <= 0 or length > MAX_BODY:
            self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "BODY_SIZE"})
            return
        try:
            raw = json.loads(self.rfile.read(length).decode())
        except Exception as e:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "INVALID_JSON", "detail": str(e)})
            return
        if not isinstance(raw, dict):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON_OBJECT_REQUIRED"})
            return
        code, value = self.g.submit(raw)
        self.send_json(code, value)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=19433)
    p.add_argument("--root", required=True)
    p.add_argument("--token-file", required=True)
    p.add_argument("--allowed-source-roots", required=True)
    p.add_argument("--max-timeout-seconds", type=int, default=14400)
    a = p.parse_args()
    g = Gateway(pathlib.Path(a.root).resolve(), pathlib.Path(a.token_file).resolve(),
                [pathlib.Path(x).resolve() for x in a.allowed_source_roots.split(",")],
                a.max_timeout_seconds)
    server = ThreadingHTTPServer((a.host, a.port), Handler)
    server.gateway = g  # type: ignore[attr-defined]
    print(json.dumps({"event": "NETCUP_GPT_ENDPOINT_STARTED", "version": VERSION,
                      "host": a.host, "port": a.port, "hostname": socket.gethostname()},
                     sort_keys=True), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
