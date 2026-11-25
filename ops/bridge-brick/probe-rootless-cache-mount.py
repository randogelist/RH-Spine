#!/usr/bin/env python3
"""Probe only the missing rootless read-only bind-mount capability on Netcup.

No Lean, Lake, Docker, sudo, service restart, package installation, or cache
modification. The actual dependency directory is only read and stat'ed.
"""
import errno
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile

HOST = "v2202607376101477840"
PLAN = pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json")
MATHLIB = pathlib.Path("/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/mathlib/.lake/build/lib/lean")
UNSHARE = "/usr/bin/unshare"
MOUNT = "/usr/bin/mount"

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def ns_ids():
    return {k: os.readlink("/proc/self/ns/" + k) for k in ("user", "mnt", "net")}

def mount(*args):
    p = subprocess.run([MOUNT, *map(str, args)], capture_output=True, text=True,
                       timeout=10, env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C"})
    if p.returncode:
        raise RuntimeError("mount rc=" + str(p.returncode) + ": " + p.stderr.strip()[:1000])

def child(root, outside):
    inside = ns_ids()
    require(all(inside[k] != outside[k] for k in inside), "namespace separation failed")
    require(os.getuid() == 0, "expected namespace-local mapped UID 0")
    require(os.getgid() == 0, "expected namespace-local mapped GID 0")
    def attach(src, dst):
        mount("--bind", src, dst)
        mount("-o", "remount,bind,ro,nosuid,nodev", dst)
        require(bool(os.statvfs(dst).f_flag & os.ST_RDONLY), "mount not read-only")
    report = {"namespace_separate":True,"synthetic_read_only_mount":False,
              "synthetic_write_rejected":False,"actual_mathlib_read_only_mount":False,
              "mathlib_root_object_present":False,"fresh_output_writable":False}
    try:
        attach(root/"fixture", root/"fixture-view")
        report["synthetic_read_only_mount"] = True
        require((root/"fixture-view/marker").read_text() == "synthetic\n", "fixture mismatch")
        try:
            with (root/"fixture-view/forbidden-write").open("x") as f:
                f.write("synthetic only")
        except OSError as e:
            require(e.errno == errno.EROFS, "write failed for a reason other than read-only mount")
            report["synthetic_write_rejected"] = True
        require(report["synthetic_write_rejected"], "read-only test unexpectedly writable")
        attach(MATHLIB, root/"mathlib-view")
        report["actual_mathlib_read_only_mount"] = True
        report["mathlib_root_object_present"] = (root/"mathlib-view/Mathlib.olean").is_file()
        require(report["mathlib_root_object_present"], "cached Mathlib root missing")
        # Read a few bytes only. Never attempt a write against the real cache.
        with (root/"mathlib-view/Mathlib.olean").open("rb") as f:
            require(len(f.read(16)) == 16, "cached object unreadable")
        (root/"out/marker").write_text("fresh output\n")
        report["fresh_output_writable"] = (root/"out/marker").read_text() == "fresh output\n"
        require(report["fresh_output_writable"], "output not writable")
        report["status"] = "ROOTLESS_READ_ONLY_BIND_CAPABILITY_PASS"
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        report.update(status="ROOTLESS_READ_ONLY_BIND_CAPABILITY_BLOCKED",
                      reason=str(exc)[:1000])
    print(json.dumps(report,sort_keys=True))

def main():
    require(socket.gethostname() == HOST, "wrong host")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 4 and sys.argv[1] == "--child", "bad child arguments")
        child(pathlib.Path(sys.argv[2]), json.loads(sys.argv[3]))
        return
    require(os.getuid() == 1001 and os.getenv("GITHUB_ACTIONS") == "true", "wrong relay identity")
    plan = json.loads(PLAN.read_text())
    require(plan["enabled"] is False and plan["request_id"] == "FD-FC-PGRH-WORK-0001", "plan identity mismatch")
    lib = next(x for x in plan["packages"] if x["name"] == "mathlib")
    require(pathlib.Path(lib["build_path"]) == MATHLIB, "unexpected dependency profile")
    require(MATHLIB.is_dir() and (MATHLIB/"Mathlib.olean").is_file(), "pinned cached object missing")
    original = (MATHLIB/"Mathlib.olean").stat()
    with tempfile.TemporaryDirectory(prefix="netcup-rootless-ro-probe-") as name:
        root = pathlib.Path(name)
        for d in ("fixture","fixture-view","mathlib-view","out"):
            (root/d).mkdir()
        (root/"fixture/marker").write_text("synthetic\n")
        p = subprocess.run(
          [UNSHARE,"--user","--map-root-user","--mount","--propagation","private",
           "--net","--pid","--fork","--kill-child","--",
           "/usr/bin/python3","-I",str(pathlib.Path(__file__).resolve()),
           "--child",str(root),json.dumps(ns_ids())],
          capture_output=True,text=True,timeout=60,
          env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C"})
        if p.returncode == 0:
            result = json.loads(p.stdout)
        else:
            result = {"status":"ROOTLESS_READ_ONLY_BIND_CAPABILITY_BLOCKED",
                      "reason":"unshare failed: "+p.stderr.strip()[:1000],
                      "namespace_separate":False}
        require(not os.path.ismount(root/"fixture-view") and not os.path.ismount(root/"mathlib-view"),
                "child mount leaked to parent")
        require((root/"fixture/marker").read_text()=="synthetic\n", "fixture modified")
        require(not (root/"fixture/forbidden-write").exists(), "unexpected fixture write")
    now = (MATHLIB/"Mathlib.olean").stat()
    require((original.st_dev,original.st_ino,original.st_size,original.st_mtime_ns)==
            (now.st_dev,now.st_ino,now.st_size,now.st_mtime_ns), "cache object changed during probe")
    result.update(schema="netcup-rootless-cache-mount-probe-v1",host=HOST,
                  runner_uid=os.getuid(),control_commit=os.environ["GITHUB_SHA"],
                  github_run_id=os.environ["GITHUB_RUN_ID"],actual_mathlib_path=str(MATHLIB),
                  child_mounts_not_visible_in_parent=True,cache_object_metadata_unchanged=True,
                  full_filesystem_isolation_verified=False,credential_isolation_verified=False,
                  actual_compiler_import_verified=False,root_privilege_used=False,
                  service_restarted=False,dependency_builds=0,lean_execution="NONE",
                  lake_execution="NONE",docker_execution="NONE",evidence_promotion="NONE",
                  classification_ceiling="INFRASTRUCTURE_ONLY")
    out = pathlib.Path("ci-results/netcup-rootless-mount-probe")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,sort_keys=True))
    print(result["status"])

if __name__=="__main__":
    main()
