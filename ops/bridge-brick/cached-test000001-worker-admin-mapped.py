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
ATTESTATION = pathlib.Path("/etc/netcup-spine-worker/TEST000001-cache.json")
PROFILE = pathlib.Path("/srv/netcup-spine-worker/TEST000001")
PLAN = pathlib.Path("/etc/netcup-spine-worker/TEST000001-plan.json")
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

def trusted_config(smoke=False):
    for p in (CONFIG, CONFIG.parent):
        st = p.lstat()
        need(st.st_uid == 0 and not (st.st_mode & 0o022) and not p.is_symlink(),
             "activation must be controlled by the server administrator")
    need(CONFIG.is_file(), "activation must be a regular file")
    a = json.loads(CONFIG.read_text())
    need(a.get("schema") == "netcup-cached-work-activation-v1", "activation schema mismatch")
    need(smoke or a.get("enabled") is True, "activation disabled")
    need(type(a.get("worker_uid")) is int and a["worker_uid"] == os.getuid() and os.getuid() != 0,
         "wrong dedicated worker identity")
    need(a.get("worker_account") == "netcup-spine-worker",
         "dedicated worker account not approved")
    import pwd
    need(pwd.getpwuid(os.getuid()).pw_name == "netcup-spine-worker", "wrong worker account")
    need(a.get("plan_git_blob") == PLAN_BLOB and a.get("source_inventory_digest") == SOURCE_DIGEST,
         "authorization does not match the exact candidate")
    if smoke:
        return a
    pc = a.get("adopted_provider_commit", "")
    need(isinstance(pc,str) and HEX40.fullmatch(pc) and pc != STANDARD_PIN and
         a.get("downstream_provider_commit") == pc and a.get("provider_sync_reviewed") is True,
         "reviewed exact provider adoption/sync required")
    need(a.get("isolation_reviewed") is True and a.get("work_request_authorized") is True,
         "worker or request not authorized")
    return a

def root_controlled_file(path):
    for p in (path,path.parent):
        st=p.lstat()
        need(st.st_uid==0 and not (st.st_mode & 0o022) and not p.is_symlink(),
             "not root-controlled: "+str(p))
    need(path.is_file(),"missing file: "+str(path))

def read_only(path):
    return bool(os.statvfs(path).f_flag & os.ST_RDONLY)

def get_mapped_libs(plan):
    root_controlled_file(ATTESTATION)
    a=json.loads(ATTESTATION.read_text())
    need(a.get("schema")=="netcup-worker-cache-attestation-v1" and
         a.get("plan_git_blob")==PLAN_BLOB and a.get("source_inventory_digest")==SOURCE_DIGEST,
         "cache preflight identity mismatch")
    need(a.get("package_revisions")=={p["name"]:p["revision"] for p in plan["packages"]},
         "cache revision attestation mismatch")
    need(a.get("dependency_content_full_audit") is False,"unexpected attestation level")
    libs=[]
    for p in plan["packages"]:
        name=p["name"]
        need(re.fullmatch(r"[A-Za-z0-9_]+",name),"bad package name")
        if p["minimum_olean_count"]:
            lib=PROFILE/"deps"/name
            need(lib.is_dir() and read_only(lib),"dependency mount not read-only: "+name)
            need(sum(1 for _ in lib.rglob("*.olean"))>=p["minimum_olean_count"],
                 "missing dependency objects: "+name)
            libs.append((name,lib))
    need((PROFILE/"deps/mathlib/Mathlib.olean").is_file(),"missing Mathlib root")
    return libs

def smoke_test(cmd, libs, job):
    inside = """import json,os,pathlib,sys
mounts=['/toolchain','/src']+sys.argv[1:]
p=pathlib.Path('/out/synthetic.txt')
p.write_text('synthetic-only')
print(json.dumps({'read_only':{m:bool(os.statvfs(m).f_flag & os.ST_RDONLY) for m in mounts},'writable_output':p.read_text()=='synthetic-only','network_namespace':os.readlink('/proc/self/ns/net'),'runner_home_visible':pathlib.Path('/home/ghrunner').exists(),'root_home_visible':pathlib.Path('/root').exists(),'activation_visible':pathlib.Path('/etc/netcup-spine-worker/TEST000001.json').exists(),'mathlib_root_present':pathlib.Path('/deps/mathlib/Mathlib.olean').is_file(),'source_present':pathlib.Path('/src/Statements.lean').is_file()}))
"""
    p=subprocess.run(cmd+["/usr/bin/python3","-I","-c",inside]+["/deps/"+n for n,_ in libs],
        capture_output=True,text=True,timeout=90,
        env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent"})
    need(p.returncode==0,"sandbox synthetic probe failed: "+p.stderr[:2000])
    d=json.loads(p.stdout)
    good=(all(d["read_only"].values()) and d["writable_output"]
          and d["network_namespace"]!=os.readlink("/proc/self/ns/net")
          and not d["runner_home_visible"] and not d["root_home_visible"]
          and not d["activation_visible"] and d["mathlib_root_present"] and d["source_present"])
    need(good,"sandbox checks failed")
    receipt={"schema":"netcup-worker-smoke-v1","status":"NETCUP_DEDICATED_WORKER_SMOKE_PASS",
             "worker_uid":os.getuid(),"plan_git_blob":PLAN_BLOB,"source_inventory_digest":SOURCE_DIGEST,
             "checks":d,"lean_execution":"NONE","proof_evidence_promotion":"NONE"}
    (job/"smoke.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))
    return 0

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-only",action="store_true")
    args=parser.parse_args()
    need(socket.gethostname() == HOST,"wrong host")
    need(not os.environ.get("GITHUB_ACTIONS") and not os.environ.get("RUNNER_TRACKING_ID"),
         "worker must not run inside GitHub Actions")
    a=trusted_config(args.smoke_only)
    root_controlled_file(PLAN)
    need(blob(PLAN)==PLAN_BLOB,"plan Git blob mismatch")
    plan=json.loads(PLAN.read_text())
    need(plan["source_inventory_digest"]==SOURCE_DIGEST and tuple(plan["modules"])==MODULES,
         "plan mismatch")
    source=PROFILE/"source"
    need(source.lstat().st_uid==0 and not (source.stat().st_mode & 0o022),"untrusted source snapshot")
    inventory=plan["source_inventory_sha256"]
    need(source.is_dir() and not source.is_symlink(),"missing staged source")
    need(set(p.name for p in source.iterdir())==set(inventory),"unexpected source files")
    need(all((source/n).is_file() and not (source/n).is_symlink() and digest(source/n)==h
             for n,h in inventory.items()),"staged source inventory mismatch")
    computed=hashlib.sha256((json.dumps(inventory,sort_keys=True,separators=(",",":"))+"\n").encode()).hexdigest()
    need(computed==SOURCE_DIGEST,"source inventory digest mismatch")
    need(blob(source/"Statements.lean")=="1cd1bce93344065936b2b392b23306254e0785ef","pinned Statements changed")
    tc=PROFILE/"toolchain"
    need(read_only(tc),"toolchain mount not read-only")
    need(digest(tc/"bin/lean")==plan["lean_executable_sha256"],"Lean executable mismatch")
    libs=get_mapped_libs(plan)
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
    cmd=[str(bwrap),"--unshare-all","--cap-drop","ALL","--die-with-parent","--new-session","--clearenv",
         "--proc","/proc","--dev","/dev","--tmpfs","/tmp",
         "--dir","/deps","--ro-bind",str(tc),"/toolchain",
         "--ro-bind",str(source),"/src","--bind",str(out),"/out",
         "--chdir","/src","--setenv","HOME","/tmp","--setenv","PATH","/toolchain/bin:/usr/bin:/bin",
         "--setenv","LEAN_PATH",":".join(["/out"]+["/deps/"+n for n,_ in libs])]
    for name in ("/usr","/bin","/lib","/lib64","/etc/ld.so.cache"):
        p=pathlib.Path(name)
        if p.is_symlink():
            cmd += ["--symlink",os.readlink(p),name]
        elif p.exists():
            cmd += ["--ro-bind",name,name]
    for name,lib in libs:
        cmd += ["--ro-bind",str(lib),"/deps/"+name]
    if args.smoke_only:
        return smoke_test(cmd,libs,job)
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
             "binary_inventory":{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file() and not p.is_symlink()},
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
