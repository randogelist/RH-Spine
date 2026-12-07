#!/usr/bin/env python3
"""Fixed Netcup-only three-module work candidate. Not installed or activated.
Requires a separately provisioned worker identity and root-owned activation.
Never invoke this from GitHub Actions. No Lake, no network, no finalizer.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import socket
import stat
import subprocess
import sys
import tempfile
import time

HOST = "v2202607376101477840"
PLAN_BLOB = "7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
SOURCE_DIGEST = "f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc"
CONFIG = pathlib.Path("/etc/netcup-spine-worker/TEST000001.json")
OUTROOT = pathlib.Path("/var/lib/netcup-spine-worker/TEST000001")
MODULES = ("Statements", "ConditionalSpine", "Audit")
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
STANDARD_PIN = "911540d4d2909ed1a99291b609a07e242167a61a"

def need(value, msg):
    if not value:
        raise RuntimeError(msg)

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def blob(p):
    b = p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def trusted_config():
    for p in (CONFIG, CONFIG.parent):
        st = p.lstat()
        need(st.st_uid == 0 and not (st.st_mode & 0o022) and not p.is_symlink(),
             "activation must be controlled by the server administrator")
    need(CONFIG.is_file(), "activation must be a regular file")
    a = json.loads(CONFIG.read_text())
    need(a.get("schema") == "netcup-cached-work-activation-v1" and a.get("enabled") is True,
         "activation disabled")
    need(type(a.get("worker_uid")) is int and a["worker_uid"] == os.getuid() and os.getuid() != 0,
         "wrong dedicated worker identity")
    need(a.get("worker_account") == "netcup-spine-worker",
         "dedicated worker account not approved")
    import pwd
    need(pwd.getpwuid(os.getuid()).pw_name == "netcup-spine-worker", "wrong worker account")
    need(a.get("plan_git_blob") == PLAN_BLOB and a.get("source_inventory_digest") == SOURCE_DIGEST,
         "authorization does not match the exact candidate")
    pc = a.get("adopted_provider_commit", "")
    need(isinstance(pc,str) and HEX40.fullmatch(pc) and pc != STANDARD_PIN and
         a.get("downstream_provider_commit") == pc and a.get("provider_sync_reviewed") is True,
         "reviewed exact provider adoption/sync required")
    need(a.get("isolation_reviewed") is True and a.get("work_request_authorized") is True,
         "worker or request not authorized")
    return a

def read_head(path):
    return subprocess.run(["/usr/bin/git","-C",str(path),"rev-parse","--verify","HEAD"],
        env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent",
             "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
             "GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"},
        check=True,capture_output=True,text=True,timeout=15).stdout.strip()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan",type=pathlib.Path,required=True)
    args=parser.parse_args()
    need(socket.gethostname() == HOST,"wrong host")
    need(not os.environ.get("GITHUB_ACTIONS") and not os.environ.get("RUNNER_TRACKING_ID"),
         "worker must not run inside GitHub Actions")
    a=trusted_config()
    need(blob(args.plan)==PLAN_BLOB,"plan Git blob mismatch")
    plan=json.loads(args.plan.read_text())
    need(plan["source_inventory_digest"]==SOURCE_DIGEST and tuple(plan["modules"])==MODULES,
         "plan mismatch")
    source=pathlib.Path(plan["source_root"])
    inventory=plan["source_inventory_sha256"]
    need(source.is_dir() and not source.is_symlink(),"missing staged source")
    need(set(p.name for p in source.iterdir())==set(inventory),"unexpected source files")
    need(all((source/n).is_file() and not (source/n).is_symlink() and digest(source/n)==h
             for n,h in inventory.items()),"staged source inventory mismatch")
    computed=hashlib.sha256((json.dumps(inventory,sort_keys=True,separators=(",",":"))+"\n").encode()).hexdigest()
    need(computed==SOURCE_DIGEST,"source inventory digest mismatch")
    need(blob(source/"Statements.lean")=="1cd1bce93344065936b2b392b23306254e0785ef","pinned Statements changed")
    tc=pathlib.Path(plan["toolchain_root"])
    need(digest(tc/"bin/lean")==plan["lean_executable_sha256"],"Lean executable mismatch")
    pkgroot=pathlib.Path(plan["packages_root"])
    libs=[]
    for pkg in plan["packages"]:
        name=pkg["name"]
        need(re.fullmatch(r"[A-Za-z0-9_]+",name),"bad package name")
        need(read_head(pkgroot/name)==pkg["revision"],"dependency revision mismatch: "+name)
        lib=pkgroot/name/".lake/build/lib/lean"
        need(str(lib)==pkg["build_path"],"dependency path mismatch")
        if pkg["minimum_olean_count"]:
            need(lib.is_dir() and sum(1 for _ in lib.rglob("*.olean")) >= pkg["minimum_olean_count"],
                 "missing dependency objects: "+name)
            libs.append((name,lib))
    need((pkgroot/"mathlib/.lake/build/lib/lean/Mathlib.olean").is_file(),"missing Mathlib root")
    # The sandbox cannot see runner home, Git credentials or receipt signing keys.
    # No writable shared dependency mounts. Never fall back if namespaces fail.
    bwrap=pathlib.Path("/usr/bin/bwrap")
    st=bwrap.stat()
    need(st.st_uid==0 and not (st.st_mode & 0o022) and bwrap.is_file(),"trusted bubblewrap unavailable")
    need(OUTROOT.is_dir() and not OUTROOT.is_symlink(),"worker output root missing")
    job=pathlib.Path(tempfile.mkdtemp(prefix="work-",dir=OUTROOT))
    os.chmod(job,0o700)
    out=job/"lib"
    out.mkdir()
    cmd=[str(bwrap),"--unshare-all","--die-with-parent","--new-session","--clearenv",
         "--proc","/proc","--dev","/dev","--tmpfs","/tmp",
         "--dir","/deps","--ro-bind",str(tc),"/toolchain",
         "--ro-bind",str(source),"/src","--bind",str(out),"/out",
         "--chdir","/src","--setenv","HOME","/tmp","--setenv","PATH","/toolchain/bin:/usr/bin:/bin",
         "--setenv","LEAN_PATH",":".join(["/out"]+["/deps/"+n for n,_ in libs])]
    for name in ("/usr","/bin","/lib","/lib64","/etc/ld.so.cache"):
        if pathlib.Path(name).exists():
            cmd += ["--ro-bind",name,name]
    for name,lib in libs:
        cmd += ["--ro-bind",str(lib),"/deps/"+name]
    logs=job/"combined.log"
    records=[]
    started=time.monotonic()
    status="FAILED"
    try:
        with logs.open("wb") as log:
            for module in MODULES:
                argv=["/toolchain/bin/lean","--root=/src","-DwarningAsError=true",
                      "-o","/out/"+module+".olean","-i","/out/"+module+".ilean",
                      "/src/"+module+".lean"]
                log.write(("\n===== "+module+" =====\n").encode());log.flush()
                t=time.monotonic()
                result=subprocess.run(cmd+argv,stdout=log,stderr=subprocess.STDOUT,timeout=600,
                                      env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent"})
                records.append({"module":module,"argv":argv,"returncode":result.returncode,
                                "elapsed_seconds":round(time.monotonic()-t,3)})
                if result.returncode != 0:
                    break
            if len(records)==3 and all(r["returncode"]==0 for r in records):
                need(all((out/(m+s)).is_file() for m in MODULES for s in (".olean",".ilean")),
                     "compiler output missing")
                status="PASS"
    except (OSError,RuntimeError,subprocess.SubprocessError) as e:
        with logs.open("ab") as log:
            log.write(("\nWORKER_FAILURE: "+type(e).__name__+"\n").encode())
    receipt={"schema":"netcup-cached-work-result-v1","request_id":plan["request_id"],
             "status":status,"classification":"NETCUP_WORK_PASS" if status=="PASS" else "NETCUP_WORK_FAILED",
             "hostname":HOST,"source_mode":plan["source_mode"],"source_commit":plan["source_commit"],
             "source_inventory_digest":SOURCE_DIGEST,"plan_git_blob":PLAN_BLOB,
             "toolchain":plan["toolchain"],"lean_executable_sha256":plan["lean_executable_sha256"],
             "dependency_package_revisions":plan["packages"],
             "compiler_commands":records,"combined_log_sha256":digest(logs),
             "binary_inventory":{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()},
             "elapsed_seconds":round(time.monotonic()-started,3),
             "dependency_content_full_audit":False,"audit_log_reviewed":False,
             "upstream_witness_admitted":False,"finalized":False,"published":False}
    (job/"result.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":status,"result_path":str(job/"result.json"),
                      "classification":receipt["classification"]},sort_keys=True))
    return 0 if status=="PASS" else 1

if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print("CACHED_WORK_BLOCKED:",type(e).__name__,str(e),file=sys.stderr)
        sys.exit(1)
