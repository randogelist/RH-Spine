#!/usr/bin/env python3
"""Non-compiling, non-privileged isolation capability test on the registered Netcup runner."""
import hashlib
import json
import os
import pathlib
import pwd
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile

HOST = "v2202607376101477840"
PLAN = "relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json"
PLAN_BLOB = "7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
CONFIG = pathlib.Path("/etc/netcup-spine-worker/TEST000001.json")
WORK_ROOT = pathlib.Path("/var/lib/netcup-spine-worker/TEST000001")

def read(path):
    try:
        return pathlib.Path(path).read_text().strip()
    except OSError:
        return None

def attrs(path):
    try:
        st = pathlib.Path(path).lstat()
        return {"present":True,"uid":st.st_uid,"gid":st.st_gid,
                "mode":oct(stat.S_IMODE(st.st_mode)),
                "symlink":stat.S_ISLNK(st.st_mode)}
    except OSError:
        return {"present":False}

def command(argv):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=20,
                           env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C"})
        return {"returncode":p.returncode,"stdout":p.stdout[:4096],"stderr":p.stderr[:4096]}
    except (OSError,subprocess.SubprocessError) as e:
        return {"returncode":None,"failure":type(e).__name__}

def main():
    if socket.gethostname()!=HOST or os.environ.get("GITHUB_ACTIONS")!="true":
        raise RuntimeError("wrong runner/host")
    root=pathlib.Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    raw=(root/PLAN).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=PLAN_BLOB:
        raise RuntimeError("plan blob mismatch")
    plan=json.loads(raw)
    if plan["enabled"] is not False or plan["status"]!="STAGED_NOT_EXECUTED":
        raise RuntimeError("plan must remain disabled")
    try:
        w=pwd.getpwnam("netcup-spine-worker")
        worker={"present":True,"uid":w.pw_uid,"gid":w.pw_gid}
    except KeyError:
        worker={"present":False}
    tc=pathlib.Path(plan["toolchain_root"])
    src=pathlib.Path(plan["source_root"])
    cache=pathlib.Path(plan["packages_root"])
    lib=cache/"mathlib/.lake/build/lib/lean"
    bwrap=pathlib.Path("/usr/bin/bwrap")
    unshare=shutil.which("unshare")
    ns_probe=command([unshare,"--user","--map-root-user","--net","--","/usr/bin/true"]) if unshare else {"returncode":None,"failure":"NOT_INSTALLED"}
    mount_probe={"status":"NOT_RUN","reason":"BWRAP_NOT_INSTALLED_OR_UNTRUSTED"}
    bmeta=attrs(bwrap)
    if bmeta.get("present") and bmeta.get("uid")==0 and not bwrap.is_symlink() and not (bwrap.stat().st_mode & 0o022):
        # Use exactly the proposed style of mount. Inspect flags, never try to
        # write an existing dependency file. Only a disposable output is writable.
        inside = """import json,os,pathlib
p=pathlib.Path('/out/probe.txt')
p.write_text('synthetic-only')
mounts={x:bool(os.statvfs(x).f_flag & os.ST_RDONLY) for x in ['/toolchain','/src','/deps/mathlib']}
print(json.dumps({'read_only':mounts,'writable_output':p.read_text()=='synthetic-only','network_namespace':os.readlink('/proc/self/ns/net'),'host_home_visible':pathlib.Path('/home/ghrunner').exists(),'runner_token_visible':pathlib.Path('/home/ghrunner/.config/netcup-gpt-endpoint/token').exists(),'worker_activation_visible':pathlib.Path('/etc/netcup-spine-worker/TEST000001.json').exists(),'mathlib_root_present':pathlib.Path('/deps/mathlib/Mathlib.olean').is_file(),'statements_source_present':pathlib.Path('/src/Statements.lean').is_file()}))
"""
        hostnet=os.readlink("/proc/self/ns/net")
        with tempfile.TemporaryDirectory(prefix="netcup-isolation-probe-") as tmp:
            argv=[str(bwrap),"--unshare-all","--die-with-parent","--new-session","--clearenv",
                  "--proc","/proc","--dev","/dev","--tmpfs","/tmp",
                  "--dir","/deps","--ro-bind",str(tc),"/toolchain",
                  "--ro-bind",str(src),"/src","--ro-bind",str(lib),"/deps/mathlib",
                  "--bind",tmp,"/out","--chdir","/src",
                  "--setenv","HOME","/tmp","--setenv","PATH","/usr/bin:/bin"]
            for path in ("/usr","/bin","/lib","/lib64","/etc/ld.so.cache"):
                if pathlib.Path(path).exists():
                    argv += ["--ro-bind",path,path]
            q=command(argv+["/usr/bin/python3","-I","-c",inside])
            mount_probe={"status":"BLOCKED","process":q}
            if q["returncode"]==0:
                v=json.loads(q["stdout"])
                passed=(all(v["read_only"].values()) and v["writable_output"]
                        and v["network_namespace"]!=hostnet and not v["host_home_visible"]
                        and not v["runner_token_visible"] and not v["worker_activation_visible"]
                        and v["mathlib_root_present"] and v["statements_source_present"])
                mount_probe={"status":"PASS" if passed else "FAILED_CHECK","checks":v,
                             "network_namespace_separate":v["network_namespace"]!=hostnet}
    report={
       "schema":"netcup-cached-worker-isolation-preflight-v1",
       "status":"INFRASTRUCTURE_CAPABILITY_PROBE_COMPLETED",
       "host":HOST,"runner_uid":os.getuid(),
       "github_run_id":os.environ["GITHUB_RUN_ID"],"control_commit":os.environ["GITHUB_SHA"],
       "plan_git_blob":PLAN_BLOB,"source_inventory_digest":plan["source_inventory_digest"],
       "worker_account":worker,"activation_file_metadata":attrs(CONFIG),
       "activation_directory_metadata":attrs(CONFIG.parent),"worker_output_root_metadata":attrs(WORK_ROOT),
       "runner_home_metadata":attrs("/home/ghrunner"),
       "staged_source_metadata":attrs(src),"mathlib_build_metadata":attrs(lib),
       "bwrap_metadata":bmeta,"bwrap_path":shutil.which("bwrap"),
       "unshare_path":unshare,"synthetic_user_network_namespace_probe":ns_probe,
       "kernel_unprivileged_userns_clone":read("/proc/sys/kernel/unprivileged_userns_clone"),
       "kernel_max_user_namespaces":read("/proc/sys/user/max_user_namespaces"),
       "kernel_apparmor_restrict_unprivileged_userns":read("/proc/sys/kernel/apparmor_restrict_unprivileged_userns"),
       "available_runtime_commands":{n:bool(shutil.which(n)) for n in ["systemd-run","podman","docker","newuidmap","newgidmap"]},
       "synthetic_read_only_sandbox_probe":mount_probe,
       "dedicated_worker_isolation_verified":False,
       "provider_sync_verified":False,"compile_request_submitted":False,
       "lean_execution":"NONE","lake_execution":"NONE","docker_execution":"NONE",
       "privilege_elevation_attempted":False,"host_configuration_changed":False,
       "classification_ceiling":"INFRASTRUCTURE_ONLY","evidence_promotion":"NONE"
    }
    out=root/"ci-results/netcup-worker-isolation"
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))
    print("NETCUP_WORKER_ISOLATION_PREFLIGHT_COMPLETED")
    print("LEAN_EXECUTION=NONE")
if __name__=="__main__":
    main()
