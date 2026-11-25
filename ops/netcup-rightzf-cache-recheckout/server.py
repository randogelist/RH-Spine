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

VERSION = "0.1.0"
REQUEST_SCHEMA = "netcup-rightzf-cache-recheckout-v1"
RESULT_SCHEMA = "netcup-rightzf-cache-recheckout-result-v1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_BODY = 1_048_576

PROVIDER_ID = "PUBLISHED_RIGHTZF_PREMISE_FREE"
PROVIDER_ROOT = pathlib.Path(
    "/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis"
)
PROVIDER_REVISION = "58afe6f4b8167e8945f7c82954b0fc477541f9d0"
PROVIDER_TOOLCHAIN = "leanprover/lean4:v4.33.1"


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


def run_capture(argv: list[str], cwd: pathlib.Path | None = None,
                env: dict[str, str] | None = None, timeout: int = 120) -> str:
    p = subprocess.run(
        argv,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout,
        check=True,
    )
    return p.stdout.strip()


def build_metadata(root: pathlib.Path) -> dict[str, Any]:
    h = hashlib.sha256()
    count = 0
    total = 0
    newest_ns = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        filenames.sort()
        base = pathlib.Path(dirpath)
        for filename in filenames:
            path = base / filename
            try:
                st = path.stat()
            except FileNotFoundError:
                continue
            rel = path.relative_to(root).as_posix()
            record = f"{rel}\0{st.st_size}\0{st.st_mtime_ns}\n".encode()
            h.update(record)
            count += 1
            total += st.st_size
            newest_ns = max(newest_ns, st.st_mtime_ns)
    return {
        "file_count": count,
        "total_file_bytes": total,
        "metadata_sha256": h.hexdigest(),
        "newest_mtime_ns": newest_ns,
    }


class Service:
    def __init__(
        self,
        root: pathlib.Path,
        token_file: pathlib.Path,
        allowed_roots: list[pathlib.Path],
        max_timeout: int,
    ) -> None:
        self.root = root
        self.token = token_file.read_text(encoding="utf-8").strip()
        if len(self.token) < 32:
            raise RuntimeError("missing/short bearer token")
        self.allowed_roots = allowed_roots
        self.max_timeout = max_timeout
        self.requests = root / "requests"
        self.work = root / "work"
        self.results = root / "results"
        for path in (root, self.requests, self.work, self.results):
            path.mkdir(parents=True, exist_ok=True)
        self.q: queue.Queue[str] = queue.Queue()
        self.lock = threading.RLock()
        self.active: str | None = None
        self._recover()
        threading.Thread(
            target=self._loop, daemon=True, name="rightzf-cache-recheckout-worker"
        ).start()

    def auth(self, header: str | None) -> bool:
        return bool(
            header
            and header.startswith("Bearer ")
            and hmac.compare_digest(header[7:], self.token)
        )

    def health(self) -> dict[str, Any]:
        return {
            "schema": "netcup-rightzf-cache-recheckout-health-v1",
            "status": "OK",
            "service_version": VERSION,
            "hostname": socket.gethostname(),
            "pid": os.getpid(),
            "active_request": self.active,
            "queue_depth": self.q.qsize(),
            "provider": {
                "id": PROVIDER_ID,
                "root": str(PROVIDER_ROOT),
                "expected_revision": PROVIDER_REVISION,
                "expected_toolchain": PROVIDER_TOOLCHAIN,
                "present": PROVIDER_ROOT.is_dir(),
                "compiled_build_present": (PROVIDER_ROOT / ".lake" / "build").is_dir(),
            },
            "execution_policy": {
                "host": "NETCUP_SERVICE_ONLY",
                "github_transport_invokes_lean": False,
                "lake_update": False,
                "cache_get": False,
                "lake_build": False,
                "docker": False,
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
        path = self.req_dir(rid) / "state.json"
        return read_json(path) if path.exists() else None

    def result(self, rid: str) -> dict[str, Any] | None:
        path = self.res_dir(rid) / "result.json"
        return read_json(path) if path.exists() else None

    def log_path(self, rid: str) -> pathlib.Path | None:
        path = self.res_dir(rid) / "combined.log"
        return path if path.exists() else None

    def submit(self, raw: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        try:
            req = self._validate(raw)
        except Exception as exc:
            return HTTPStatus.BAD_REQUEST, {
                "schema": "netcup-rightzf-cache-recheckout-error-v1",
                "error": "INVALID_REQUEST",
                "detail": str(exc),
            }

        rid = req["request_id"]
        request_hash = hashlib.sha256(
            json.dumps(
                {k: v for k, v in req.items() if k != "cutout_path"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()

        with self.lock:
            old = self.state(rid)
            if old:
                if old.get("request_hash") != request_hash:
                    return HTTPStatus.CONFLICT, {"error": "REQUEST_ID_REUSE"}
                return HTTPStatus.OK, old

            req_dir = self.req_dir(rid)
            req_dir.mkdir(parents=True)
            cutout_copy = req_dir / "PublishedRightZeroFreePremiseFree.lean"
            shutil.copy2(pathlib.Path(req["cutout_path"]), cutout_copy)
            req["cutout_path"] = str(cutout_copy)
            write_json(req_dir / "request.json", req)
            state = {
                "schema": "netcup-rightzf-cache-recheckout-state-v1",
                "request_id": rid,
                "request_hash": request_hash,
                "status": "QUEUED",
                "classification": "SOURCE_CANDIDATE",
                "submitted_utc": now(),
                "updated_utc": now(),
                "result_available": False,
            }
            write_json(req_dir / "state.json", state)
            self.q.put(rid)
            return HTTPStatus.ACCEPTED, state

    def _validate(self, raw: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "schema",
            "request_id",
            "provider_id",
            "cutout_path",
            "expected_cutout_sha256",
            "expected_provider_revision",
            "expected_toolchain",
            "timeout_seconds",
            "retain_checkout",
            "evidence_limit",
        }
        extra = set(raw) - allowed
        if extra:
            raise ValueError(f"unknown fields: {sorted(extra)}")
        if raw.get("schema") != REQUEST_SCHEMA:
            raise ValueError("schema mismatch")
        rid = raw.get("request_id")
        if not isinstance(rid, str) or not ID_RE.fullmatch(rid):
            raise ValueError("invalid request_id")
        if raw.get("provider_id") != PROVIDER_ID:
            raise ValueError("provider_id mismatch")
        if raw.get("expected_provider_revision") != PROVIDER_REVISION:
            raise ValueError("provider revision mismatch")
        if raw.get("expected_toolchain") != PROVIDER_TOOLCHAIN:
            raise ValueError("toolchain mismatch")
        expected_cutout = raw.get("expected_cutout_sha256")
        if not isinstance(expected_cutout, str) or not HEX64_RE.fullmatch(expected_cutout):
            raise ValueError("invalid cutout hash")
        cutout = pathlib.Path(str(raw.get("cutout_path", "")))
        if (
            not cutout.is_absolute()
            or not cutout.is_file()
            or cutout.suffix != ".lean"
            or not under(cutout, self.allowed_roots)
        ):
            raise ValueError("cutout_path outside allowed roots")
        if sha256_file(cutout) != expected_cutout:
            raise ValueError("cutout hash mismatch")
        timeout = raw.get("timeout_seconds", 14_400)
        if not isinstance(timeout, int) or timeout < 60 or timeout > self.max_timeout:
            raise ValueError("invalid timeout")
        return {
            "schema": REQUEST_SCHEMA,
            "request_id": rid,
            "provider_id": PROVIDER_ID,
            "cutout_path": str(cutout.resolve()),
            "expected_cutout_sha256": expected_cutout,
            "expected_provider_revision": PROVIDER_REVISION,
            "expected_toolchain": PROVIDER_TOOLCHAIN,
            "timeout_seconds": timeout,
            "retain_checkout": bool(raw.get("retain_checkout", True)),
            "evidence_limit": str(
                raw.get(
                    "evidence_limit",
                    "Successful cached re-checkout is NETCUP_WORK_PASS only.",
                )
            ),
        }

    def _recover(self) -> None:
        for path in self.requests.glob("*/state.json"):
            try:
                state = read_json(path)
                if state.get("status") in {"QUEUED", "RUNNING"}:
                    state.update(
                        status="INTERRUPTED",
                        classification="NETCUP_WORK_FAILED",
                        result_available=False,
                        updated_utc=now(),
                    )
                    write_json(path, state)
            except Exception:
                pass

    def _set_state(self, rid: str, **changes: Any) -> None:
        with self.lock:
            path = self.req_dir(rid) / "state.json"
            state = read_json(path)
            state.update(changes)
            state["updated_utc"] = now()
            write_json(path, state)

    def _loop(self) -> None:
        while True:
            rid = self.q.get()
            try:
                self.active = rid
                self._run(rid)
            except Exception as exc:
                out = self.res_dir(rid)
                out.mkdir(parents=True, exist_ok=True)
                with (out / "combined.log").open("a", encoding="utf-8") as log:
                    log.write(f"\nINTERNAL_FAILURE: {type(exc).__name__}: {exc}\n")
                write_json(
                    out / "result.json",
                    {
                        "schema": RESULT_SCHEMA,
                        "request_id": rid,
                        "status": "FAILED",
                        "classification": "NETCUP_WORK_FAILED",
                        "failure_kind": "INTERNAL_FAILURE",
                        "detail": f"{type(exc).__name__}: {exc}",
                        "completed_utc": now(),
                    },
                )
                try:
                    self._set_state(
                        rid,
                        status="FAILED",
                        classification="NETCUP_WORK_FAILED",
                        result_available=True,
                    )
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

        start = time.monotonic()
        provider = PROVIDER_ROOT
        checkout = self.work / rid / "checkout"
        cutout = pathlib.Path(req["cutout_path"])
        if checkout.parent.exists():
            shutil.rmtree(checkout.parent)
        checkout.parent.mkdir(parents=True, exist_ok=True)

        home = pathlib.Path("/home/ghrunner")
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(home),
                "ELAN_HOME": str(home / ".elan"),
                "XDG_CACHE_HOME": str(home / ".cache"),
                "PATH": f"{home / '.elan' / 'bin'}:/usr/local/bin:/usr/bin:/bin",
                "NETCUP_RIGHTZF_REQUEST_ID": rid,
            }
        )

        status = "PASS"
        failure: str | None = None
        command_record: dict[str, Any] | None = None
        provider_head = ""
        provider_status_before = ""
        provider_status_after = ""
        build_before: dict[str, Any] = {}
        build_after: dict[str, Any] = {}
        lake_manifest_sha = None

        with log_path.open("w", encoding="utf-8", buffering=1) as log:
            log.write(f"NETCUP_RIGHTZF_CACHE_RECHECKOUT request_id={rid}\n")
            log.write(f"hostname={socket.gethostname()}\n")
            log.write("github_transport_invokes_lean=false\n")
            log.write("lean_execution_host=NETCUP_PERSISTENT_SERVICE\n")
            log.write("lake_update=false\ncache_get=false\nlake_build=false\ndocker=false\n")

            required = [
                provider / ".git",
                provider / ".lake" / "build",
                provider / ".lake" / "packages",
                provider / "lean-toolchain",
            ]
            missing = [str(path) for path in required if not path.exists()]
            if missing:
                raise RuntimeError(f"provider cache missing: {missing}")

            provider_head = run_capture(
                ["git", "-C", str(provider), "rev-parse", "HEAD"], timeout=30
            )
            if provider_head != PROVIDER_REVISION:
                raise RuntimeError(
                    f"provider HEAD mismatch: {provider_head} != {PROVIDER_REVISION}"
                )
            provider_status_before = run_capture(
                ["git", "-C", str(provider), "status", "--porcelain", "--untracked-files=all"],
                timeout=120,
            )
            if provider_status_before:
                raise RuntimeError(
                    "provider source tree dirty before re-checkout: "
                    + provider_status_before[:1000]
                )
            toolchain = (provider / "lean-toolchain").read_text().strip()
            if toolchain != PROVIDER_TOOLCHAIN:
                raise RuntimeError(
                    f"provider toolchain mismatch: {toolchain} != {PROVIDER_TOOLCHAIN}"
                )

            manifest = provider / "lake-manifest.json"
            if manifest.is_file():
                lake_manifest_sha = sha256_file(manifest)

            log.write("computing_provider_build_metadata_before=true\n")
            build_before = build_metadata(provider / ".lake" / "build")
            write_json(out / "provider-build-before.json", build_before)

            clone_start = time.monotonic()
            clone_argv = [
                "git",
                "clone",
                "--shared",
                "--no-checkout",
                str(provider),
                str(checkout),
            ]
            log.write("\n===== fresh-source-recheckout =====\n")
            log.write("+ " + " ".join(clone_argv) + "\n")
            subprocess.run(
                clone_argv,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(checkout), "checkout", "--detach", "--force", PROVIDER_REVISION],
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                check=True,
            )
            clone_elapsed = round(time.monotonic() - clone_start, 3)
            log.write(f"fresh_checkout_elapsed_seconds={clone_elapsed}\n")

            checkout_head = run_capture(
                ["git", "-C", str(checkout), "rev-parse", "HEAD"], timeout=30
            )
            if checkout_head != PROVIDER_REVISION:
                raise RuntimeError("fresh checkout revision mismatch")
            checkout_clean = run_capture(
                ["git", "-C", str(checkout), "status", "--porcelain", "--untracked-files=all"],
                timeout=120,
            )
            if checkout_clean:
                raise RuntimeError("fresh checkout is dirty before cache attachment")

            lake_link = checkout / ".lake"
            if lake_link.exists() or lake_link.is_symlink():
                raise RuntimeError("fresh checkout unexpectedly contains .lake")
            lake_link.symlink_to(provider / ".lake", target_is_directory=True)
            if manifest.is_file() and not (checkout / "lake-manifest.json").exists():
                (checkout / "lake-manifest.json").symlink_to(manifest)

            log.write(f"fresh_checkout={checkout}\n")
            log.write(f"attached_cache={provider / '.lake'}\n")
            log.write(f"cutout_sha256={sha256_file(cutout)}\n")
            log.write(f"provider_build_files={build_before.get('file_count')}\n")
            log.write(f"provider_build_bytes={build_before.get('total_file_bytes')}\n")

            command = ["lake", "env", "lean", str(cutout)]
            log.write("\n===== cached-cutout-elaboration =====\n")
            log.write("+ " + " ".join(command) + "\n")
            command_start = time.monotonic()
            proc = subprocess.Popen(
                command,
                cwd=checkout,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )
            try:
                returncode = proc.wait(timeout=req["timeout_seconds"])
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=20)
                returncode = 124
                status = "TIMEOUT"
                failure = "CUTOUT_TIMEOUT"
            command_elapsed = round(time.monotonic() - command_start, 3)
            command_record = {
                "argv": command,
                "returncode": returncode,
                "elapsed_seconds": command_elapsed,
                "cwd": str(checkout),
            }
            log.write(
                f"returncode={returncode} elapsed_seconds={command_elapsed}\n"
            )
            if returncode != 0 and status != "TIMEOUT":
                status = "FAILED"
                failure = "CUTOUT_ELABORATION_FAILED"

            provider_status_after = run_capture(
                ["git", "-C", str(provider), "status", "--porcelain", "--untracked-files=all"],
                timeout=120,
            )
            log.write("computing_provider_build_metadata_after=true\n")
            build_after = build_metadata(provider / ".lake" / "build")
            write_json(out / "provider-build-after.json", build_after)
            metadata_unchanged = build_before == build_after
            source_unchanged = provider_status_before == provider_status_after == ""
            log.write(f"provider_source_unchanged={str(source_unchanged).lower()}\n")
            log.write(
                f"provider_build_metadata_unchanged={str(metadata_unchanged).lower()}\n"
            )
            if status == "PASS" and (not metadata_unchanged or not source_unchanged):
                status = "FAILED"
                failure = "PROVIDER_CACHE_MUTATED"

            output_files = []
            for suffix in (".olean", ".ilean"):
                path = cutout.with_suffix(suffix)
                if path.is_file():
                    target = out / path.name
                    shutil.copy2(path, target)
                    output_files.append(
                        {
                            "name": target.name,
                            "size_bytes": target.stat().st_size,
                            "sha256": sha256_file(target),
                        }
                    )
                    path.unlink()

            log.write(f"\nNETCUP_RIGHTZF_CACHE_RECHECKOUT={status}\n")

        result = {
            "schema": RESULT_SCHEMA,
            "request_id": rid,
            "status": status,
            "classification": (
                "NETCUP_WORK_PASS" if status == "PASS" else "NETCUP_WORK_FAILED"
            ),
            "failure_kind": failure,
            "provider_id": PROVIDER_ID,
            "provider_root": str(provider),
            "provider_revision": provider_head,
            "expected_toolchain": PROVIDER_TOOLCHAIN,
            "fresh_checkout": str(checkout),
            "fresh_checkout_retained": req["retain_checkout"],
            "cutout_sha256": sha256_file(cutout),
            "lake_manifest_sha256": lake_manifest_sha,
            "provider_source_unchanged": provider_status_before == provider_status_after == "",
            "provider_build_metadata_before": build_before,
            "provider_build_metadata_after": build_after,
            "provider_build_metadata_unchanged": build_before == build_after,
            "commands_forbidden_and_not_run": [
                "lake update",
                "lake exe cache get",
                "lake build",
                "docker build",
                "docker run",
            ],
            "lean_command": command_record,
            "output_files": output_files,
            "combined_log_sha256": sha256_file(log_path),
            "elapsed_seconds": round(time.monotonic() - start, 3),
            "completed_utc": now(),
            "evidence_limit": req["evidence_limit"],
            "non_implications": [
                "NETCUP_WORK_PASS != NETCUP_FINAL_PASS",
                "CACHE_RECHECKOUT_PASS != CLEAN_REBUILD",
                "CACHE_RECHECKOUT_PASS != CI_PUBLISHED_BINARY",
            ],
        }
        write_json(out / "result.json", result)

        if not req["retain_checkout"] and checkout.parent.exists():
            shutil.rmtree(checkout.parent)

        self._set_state(
            rid,
            status=status,
            classification=result["classification"],
            result_available=True,
            completed_utc=result["completed_utc"],
        )


class Handler(BaseHTTPRequestHandler):
    server_version = "NetcupRightZFCacheRecheckout/0.1"

    @property
    def service(self) -> Service:
        return self.server.service  # type: ignore[attr-defined]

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
        if self.service.auth(self.headers.get("Authorization")):
            return True
        self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "UNAUTHORIZED"})
        return False

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path == "/v1/health":
            self.send_json(HTTPStatus.OK, self.service.health())
            return
        if not self.require_auth():
            return
        match = re.fullmatch(
            r"/v1/recheckouts/([A-Za-z0-9][A-Za-z0-9._-]{2,127})", path
        )
        if match:
            state = self.service.state(match.group(1))
            if state is None:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "NOT_FOUND"})
            else:
                result = self.service.result(match.group(1))
                if result is not None:
                    state = dict(state, result=result)
                self.send_json(HTTPStatus.OK, state)
            return
        match = re.fullmatch(
            r"/v1/recheckouts/([A-Za-z0-9][A-Za-z0-9._-]{2,127})/(result|log)",
            path,
        )
        if match:
            rid, kind = match.groups()
            if kind == "result":
                result = self.service.result(rid)
                if result is None:
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "RESULT_NOT_FOUND"})
                else:
                    self.send_json(HTTPStatus.OK, result)
            else:
                log_path = self.service.log_path(rid)
                if log_path is None:
                    self.send_json(HTTPStatus.NOT_FOUND, {"error": "LOG_NOT_FOUND"})
                else:
                    self.send_text(HTTPStatus.OK, log_path.read_bytes())
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "NOT_FOUND"})

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/v1/recheckouts":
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
            self.send_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "BODY_SIZE"}
            )
            return
        try:
            raw = json.loads(self.rfile.read(length).decode())
        except Exception as exc:
            self.send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "INVALID_JSON", "detail": str(exc)},
            )
            return
        if not isinstance(raw, dict):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON_OBJECT_REQUIRED"})
            return
        code, value = self.service.submit(raw)
        self.send_json(code, value)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=19436)
    parser.add_argument("--root", required=True)
    parser.add_argument("--token-file", required=True)
    parser.add_argument("--allowed-source-roots", required=True)
    parser.add_argument("--max-timeout-seconds", type=int, default=14_400)
    args = parser.parse_args()

    service = Service(
        pathlib.Path(args.root).resolve(),
        pathlib.Path(args.token_file).resolve(),
        [pathlib.Path(item).resolve() for item in args.allowed_source_roots.split(",")],
        args.max_timeout_seconds,
    )
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.service = service  # type: ignore[attr-defined]
    print(
        json.dumps(
            {
                "event": "NETCUP_RIGHTZF_CACHE_RECHECKOUT_SERVICE_STARTED",
                "version": VERSION,
                "host": args.host,
                "port": args.port,
                "hostname": socket.gethostname(),
            },
            sort_keys=True,
        ),
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
