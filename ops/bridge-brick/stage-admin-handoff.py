#!/usr/bin/env python3
"""Stage a reviewed installer as data. Never execute it or request privilege."""
import ast
import hashlib
import json
import os
import pathlib
import socket
import stat
import tempfile

HOST = "v2202607376101477840"
BLOB = "1c73f1c8307f3f1adc4029d5fe1c2fd16c666383"
NAME = "provision-test000001-admin-v2.py"
SOURCE = pathlib.Path("ops/bridge-brick") / NAME
ROOT = pathlib.Path("/home/ghrunner/netcup-spines/preflight/admin-handoff")

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def check_directory(path):
    m = path.lstat()
    need(stat.S_ISDIR(m.st_mode) and m.st_uid == os.getuid() and not m.st_mode & 0o022,
         "unsafe handoff directory: " + str(path))

def main():
    need(socket.gethostname() == HOST and os.getuid() == 1001 and
         os.environ.get("GITHUB_ACTIONS") == "true", "wrong runner identity")
    need(SOURCE.is_file() and not SOURCE.is_symlink(), "installer missing")
    data = SOURCE.read_bytes()
    need(len(data) <= 256 * 1024, "unexpected installer size")
    actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    need(actual == BLOB, "installer Git blob mismatch")
    ast.parse(data.decode("utf-8"), filename=NAME)
    sha = hashlib.sha256(data).hexdigest()
    for d in (ROOT.parent.parent, ROOT.parent, ROOT):
        d.mkdir(mode=0o700, exist_ok=True)
        check_directory(d)
    dest = ROOT / BLOB
    dest.mkdir(mode=0o700, exist_ok=True)
    check_directory(dest)
    path = dest / NAME
    if not path.exists():
        # Exclusive create; no replacement of an existing file.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid() and
         not s.st_mode & 0o222 and path.read_bytes() == data, "staged bytes mismatch")
    report = {
        "schema": "netcup-admin-handoff-staging-v1",
        "status": "ADMIN_INSTALLER_STAGED_AS_DATA",
        "host": HOST,
        "github_run_id": os.environ["GITHUB_RUN_ID"],
        "control_commit": os.environ["GITHUB_SHA"],
        "installer_path": str(path),
        "installer_git_blob": BLOB,
        "installer_sha256": sha,
        "installer_bytes": len(data),
        "installer_executed": False,
        "root_access_used": False,
        "lean_execution": "NONE",
        "lake_execution": "NONE",
        "deployment_verified": False,
        "evidence_promotion": "NONE",
    }
    out = pathlib.Path("ci-results/netcup-admin-handoff")
    out.mkdir(parents=True, exist_ok=False)
    (out / "receipt.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, sort_keys=True))
    print("ADMIN_INSTALLER_STAGED_AS_DATA")

if __name__ == "__main__":
    main()
