#!/usr/bin/env python3
"""Fixed cached-mode sidecar candidate. Trusted TEST000001 source only.

The running v0.2 gateway is not changed. This fixed release is explicitly
authorized; an independent host manager starts it idle. Smoke uses Python only.
This is not a general untrusted-code sandbox or a final receipt authority.
"""
import argparse
import base64
import fcntl
import hashlib
import json
import os
import pathlib
import shutil
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import re

HOST = "v2202607376101477840"
UID = 1001
PLAN_BLOB = "81d923c6fd6eddb2965e2fd735328115c6479019"
SOURCE_DIGEST = "a657ce84eb35a10ca738e96c29f44e540fa18a667f939360219fb0b138864c24"
RID = "FD-FC-PGRH-WORK-0002"
LANE = pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v2")
SELF = pathlib.Path(__file__).resolve()
SOCK = LANE / "relay.sock"
PLAN = LANE / "plan.json"
OUTPUT = LANE / "attempts"
STATE = LANE / "work-state.json"
AUTH = LANE / "authorization.json"
LOCK = threading.RLock()
OLD_PROVIDER_PIN = "911540d4d2909ed1a99291b609a07e242167a61a"
APPROVED_PROVIDER_PIN = "907982e75e97f285a5461cba0ed2511122698be6"
APPROVED_DOWNSTREAM_SYNC = "9157e5ed0146b2fde57c61c5d6c4813791cef047"
APPROVED_DOWNSTREAM_REPO = "randogelist/Finite-Dirichlet-Factorization-Closure-of-GRH"
APPROVED_DOWNSTREAM_BRANCH = "spine/Spine_0001/top"
APPROVED_SOURCE_BASE = "3fd7ad98eba140d63c76cbb7a351477605deddbb"
LAUNCH_ANCESTRY = None
MAX_LOG = 32 * 1024 * 1024
# Exact fixed work authorization; no request can change this pin.
WORK_ENABLED = True
MODULES = ("Statements", "ConditionalSpine", "Audit")
COMPILE_MODULES = ("ConditionalSpine", "Audit")
MAX = 1024 * 1024
CLEAN_ENV = {"PATH":"/usr/sbin:/usr/bin:/sbin:/bin","HOME":"/nonexistent","LC_ALL":"C"}

def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def blob(path):
    b=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def checked_dir(p):
    s=p.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==UID and not (s.st_mode&0o077),
         "private lane directory required: "+str(p))

def profile():
    need(PLAN.is_file() and not PLAN.is_symlink() and blob(PLAN)==PLAN_BLOB,
         "immutable plan blob mismatch")
    p=json.loads(PLAN.read_text())
    need(p["enabled"] is False and p["request_id"]==RID and
         p["source_inventory_digest"]==SOURCE_DIGEST and tuple(p["modules"])==MODULES and
         tuple(p["compile_modules"])==COMPILE_MODULES and p["reuse"]["require_exact_binary_reuse"] is True,
         "unexpected plan")
    source=pathlib.Path(p["source_root"])
    inv=p["source_inventory_sha256"]
    need(source.is_dir() and not source.is_symlink() and
         set(x.name for x in source.iterdir())==set(inv),"source inventory mismatch")
    for name,h in inv.items():
        f=source/name
        need(f.is_file() and not f.is_symlink() and digest(f)==h,"source hash mismatch: "+name)
    need(hashlib.sha256((json.dumps(inv,sort_keys=True,separators=(",",":"))+"\n").encode()).hexdigest()==SOURCE_DIGEST,
         "source digest mismatch")
    tc=pathlib.Path(p["toolchain_root"])
    need(digest(tc/"bin/lean")==p["lean_executable_sha256"],"compiler hash mismatch")
    pkgroot=pathlib.Path(p["packages_root"])
    for pkg in p["packages"]:
        root=pkgroot/pkg["name"]
        got=subprocess.run(["/usr/bin/git","-C",str(root),"rev-parse","--verify","HEAD"],
            capture_output=True,text=True,check=True,timeout=10,
            env={**CLEAN_ENV,"GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1",
                 "GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"}).stdout.strip()
        need(got==pkg["revision"],"package revision mismatch: "+pkg["name"])
        if pkg["minimum_olean_count"]:
            path=pathlib.Path(pkg["build_path"])
            need(path==root/".lake/build/lib/lean" and path.is_dir(),"missing pinned build path")
            need(sum(1 for _ in path.rglob("*.olean"))>=pkg["minimum_olean_count"],
                 "missing cached objects: "+pkg["name"])
    return p

def read_regular(path, limit):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_size<=limit,"invalid file size/type")
        data=f.read(limit+1)
        need(len(data)<=limit,"oversized file")
        return data

def atomic(path,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()
    fd,tmp=tempfile.mkstemp(prefix=".state-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(d)
        finally: os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def authorization():
    need(WORK_ENABLED,"compiler disabled in this release")
    pin=APPROVED_PROVIDER_PIN
    need(isinstance(pin,str) and re.fullmatch(r"[0-9a-f]{40}",pin) and pin!=OLD_PROVIDER_PIN,
         "adopted provider pin not embedded in reviewed release")
    a=json.loads(read_regular(AUTH,MAX))
    need(a.get("schema")=="netcup-fixed-cached-work-authorization-v1" and
         a.get("request_id")==RID and a.get("plan_git_blob")==PLAN_BLOB and
         a.get("source_inventory_digest")==SOURCE_DIGEST and
         a.get("provider_commit")==pin and a.get("downstream_provider_commit")==pin and
         a.get("downstream_sync_commit")==APPROVED_DOWNSTREAM_SYNC and
         a.get("downstream_repository")==APPROVED_DOWNSTREAM_REPO and
         a.get("downstream_branch")==APPROVED_DOWNSTREAM_BRANCH and
         a.get("source_base_commit")==APPROVED_SOURCE_BASE and
         a.get("worker_git_blob")==blob(SELF) and
         a.get("reuse_statements_required") is True and a.get("warning_as_error") is True and
         a.get("explicit_compile_authorized") is True and
         a.get("provider_sync_reviewed") is True and
         a.get("fixed_source_reviewed") is True and
         a.get("finalize") is False and a.get("publish") is False and
         isinstance(a.get("authorization_record"),str) and a["authorization_record"].strip(),
         "exact work authorization missing or mismatched")
    return a

def verified_parent_bytes(p):
    """Validate the terminal parent receipt and read exactly its two retained objects."""
    reuse=p["reuse"]
    parent=pathlib.Path(reuse["parent_lane"])
    checked_dir(parent)
    state=json.loads(read_regular(parent/"work-state.json",MAX))
    need(state.get("request_id")==reuse["parent_request_id"] and state.get("status")=="FAILED" and
         state.get("result_sha256")==reuse["parent_result_sha256"],"parent terminal receipt mismatch")
    name=state.get("job_directory")
    need(isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"parent result path mismatch")
    job=parent/"attempts"/name
    checked_dir(job)
    raw=read_regular(job/"result.json",MAX)
    need(hashlib.sha256(raw).hexdigest()==reuse["parent_result_sha256"],"parent result bytes changed")
    result=json.loads(raw)
    need(result.get("request_id")==reuse["parent_request_id"] and result.get("status")=="FAILED" and
         result.get("hostname")==HOST and result.get("plan_git_blob")==reuse["parent_plan_git_blob"] and
         result.get("source_inventory_digest")==reuse["parent_source_inventory_digest"] and
         result.get("worker_git_blob")==reuse["parent_worker_git_blob"] and
         result.get("source_commit")==p["source_commit"] and
         result.get("provider_commit")==p["provider_pin"] and
         result.get("downstream_sync_commit")==p["downstream_sync_commit"] and
         result.get("toolchain")==p["toolchain"] and
         result.get("compiler_sha256")==p["lean_executable_sha256"] and
         result.get("dependency_package_revisions")=={x["name"]:x["revision"] for x in p["packages"]} and
         result.get("exact_source_file_hashes",{}).get("Statements.lean")==reuse["source_sha256"] and
         p["source_inventory_sha256"]["Statements.lean"]==reuse["source_sha256"] and
         result.get("binary_inventory")==reuse["binary_inventory"],"parent source/compiler/dependency identity mismatch")
    commands=result.get("compiler_commands",[])
    need(len(commands)==2 and commands[0].get("module")=="Statements" and
         commands[0].get("returncode")==0 and "-DwarningAsError=true" in commands[0].get("compiler_argv",[]) and
         commands[1].get("module")=="ConditionalSpine" and commands[1].get("returncode")!=0,
         "parent module success not established")
    need(hashlib.sha256(read_regular(job/"source/Statements.lean",MAX)).hexdigest()==reuse["source_sha256"],
         "retained parent Statements source mismatch")
    need(set(reuse["binary_inventory"])=={"Statements.olean","Statements.ilean"},"unexpected reuse inventory")
    values={}
    for name,info in reuse["binary_inventory"].items():
        data=read_regular(job/"out"/name,64*MAX)
        need(len(data)==info["bytes"] and hashlib.sha256(data).hexdigest()==info["sha256"],
             "retained parent binary bytes mismatch: "+name)
        values[name]=data
    return values

def seed_reused_module(p,job):
    out=job/"out"
    out.mkdir(mode=0o700,exist_ok=False)
    values=verified_parent_bytes(p)
    for name,data in values.items():
        fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    verify_reused_module(p,job)
    return {"module":"Statements","mode":"HASH_VERIFIED_REUSE",
            "parent_request_id":p["reuse"]["parent_request_id"],
            "parent_result_sha256":p["reuse"]["parent_result_sha256"],
            "source_sha256":p["reuse"]["source_sha256"],
            "binary_inventory":p["reuse"]["binary_inventory"],
            "actual_binary_bytes_verified":True,"recompiled":False}

def verify_reused_module(p,job):
    for name,info in p["reuse"]["binary_inventory"].items():
        data=read_regular(job/"out"/name,64*MAX)
        need(len(data)==info["bytes"] and hashlib.sha256(data).hexdigest()==info["sha256"],
             "reused candidate binary changed: "+name)

def snapshot(p,job):
    dest=job/"source"
    dest.mkdir(mode=0o700,exist_ok=True)
    inv=p["source_inventory_sha256"]
    src=pathlib.Path(p["source_root"])
    for name,h in inv.items():
        need(pathlib.PurePath(name).name==name,"unsafe snapshot name")
        data=read_regular(src/name,MAX)
        need(hashlib.sha256(data).hexdigest()==h,"source changed during snapshot")
        f=dest/name
        if not f.exists():
            fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
            with os.fdopen(fd,"wb") as out: out.write(data)
    verify_snapshot(p,job)
    return dest

def verify_snapshot(p,job):
    dest=job/"source"
    need(dest.is_dir() and not dest.is_symlink(),"missing candidate source snapshot")
    inv=p["source_inventory_sha256"]
    need(set(f.name for f in dest.iterdir())==set(inv),"candidate source inventory changed")
    for name,h in inv.items():
        need(hashlib.sha256(read_regular(dest/name,MAX)).hexdigest()==h,"candidate source hash mismatch")
    return dest

def ns():
    return {k:os.readlink("/proc/self/ns/"+k) for k in ("user","mnt","net","pid")}

def call(argv, cwd=None):
    q=subprocess.run(argv,cwd=cwd,capture_output=True,text=True,timeout=25,env=CLEAN_ENV)
    need(q.returncode==0,argv[0]+" failed: "+q.stderr[:1200])
    return q.stdout

def mnt(*args):
    return call(["/usr/bin/mount",*map(str,args)])

SMOKE = r"""import errno,json,os,pathlib,socket,sys
p=pathlib.Path
mounts=['/toolchain','/src','/fixture']+sys.argv[1:]
flags={m:bool(os.statvfs(m).f_flag & os.ST_RDONLY) for m in mounts}
out=p('/out/smoke.txt')
out.write_text('synthetic-only\n')
status={}
for line in p('/proc/self/status').read_text().splitlines():
    if ':' in line:
        k,v=line.split(':',1)
        if k in ('CapEff','CapPrm','CapBnd','NoNewPrivs'): status[k]=v.strip()
probe=p('/fixture/forbidden-write')
blocked=False
try:
    with probe.open('x') as f: f.write('should not write')
except OSError as e:
    blocked=e.errno==errno.EROFS
interfaces=sorted(socket.if_nameindex())
root_entries=sorted(x.name for x in p('/').iterdir())
result={'schema':'netcup-cached-mode-sandbox-smoke-v1','read_only_mounts':flags,
        'synthetic_write_rejected':blocked,'root_read_only':bool(os.statvfs('/').f_flag&os.ST_RDONLY),
        'fresh_output_writable':out.read_text()=='synthetic-only\n',
        'network_namespace':os.readlink('/proc/self/ns/net'),
        'pid_namespace':os.readlink('/proc/self/ns/pid'),
        'network_interfaces':[name for _,name in interfaces],
        'capability_state':status,'runner_home_visible':p('/home/ghrunner').exists(),
        'root_home_visible':p('/root').exists(),'old_root_visible':p('/.oldroot').exists(),
        'runner_token_visible':p('/home/ghrunner/.config/netcup-gpt-endpoint/token').exists(),
        'mathlib_present':p('/deps/mathlib/Mathlib.olean').is_file(),
        'pinned_source_present':p('/src/Statements.lean').is_file(),
        'root_entries':root_entries}
print(json.dumps(result,sort_keys=True))
"""

def child(args):
    # Only a child of a dedicated unshare invocation may mount anything.
    p=profile()
    outside=json.loads(args.outer_ns)
    need(os.getuid()==0 and os.getgid()==0 and all(ns()[k]!=v for k,v in outside.items()),
         "not a private namespace")
    uidmap=pathlib.Path("/proc/self/uid_map").read_text().split()
    need(uidmap==["0",str(UID),"1"],"unexpected UID map")
    root=pathlib.Path(args.root)
    out=pathlib.Path(args.output)
    need(root.parent==out.parent and root.name=="root" and out.name=="out",
         "unexpected sandbox directories")
    # A new root, not a read-only alias within the host root filesystem.
    mnt("-t","tmpfs","-o","size=64m,mode=0755,uid=0,gid=0,nosuid,nodev","tmpfs",root)
    def d(rel):
        q=root/rel.lstrip("/")
        q.mkdir(parents=True,exist_ok=True)
        return q
    def attach(src,rel,device=False):
        src=pathlib.Path(src)
        dst=root/rel.lstrip("/")
        dst.parent.mkdir(parents=True,exist_ok=True)
        if src.is_dir(): dst.mkdir(exist_ok=True)
        else: dst.touch(exist_ok=False)
        mnt("--bind",src,dst)
        mnt("-o","remount,bind,ro,nosuid"+("" if device else ",nodev"),dst)
        need(bool(os.statvfs(dst).f_flag&os.ST_RDONLY),"not read-only: "+rel)
    def system_path(name):
        src=pathlib.Path("/"+name)
        dst=root/name
        if src.is_symlink():
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.symlink_to(os.readlink(src))
        elif src.exists():
            attach(src,"/"+name)
    # Deliberately exclude /home, /root, host /etc, /usr/local and runner state.
    for name in ("usr/bin","usr/lib","usr/lib64","bin","lib","lib64"):
        system_path(name)
    d("etc")
    if pathlib.Path("/etc/ld.so.cache").is_file():
        attach("/etc/ld.so.cache","/etc/ld.so.cache")
    (root/"etc/passwd").write_text("root:x:0:0:namespace worker:/tmp:/usr/bin/false\n")
    (root/"etc/group").write_text("root:x:0:\n")
    d("dev")
    for name in ("null","zero","urandom","random"):
        src=pathlib.Path("/dev")/name
        need(stat.S_ISCHR(src.stat().st_mode),"unexpected device")
        attach(src,"/dev/"+name,device=True)
    d("proc")
    mnt("-t","proc","-o","nosuid,nodev,noexec","proc",root/"proc")
    d("tmp")
    mnt("-t","tmpfs","-o","size=256m,mode=1777,nosuid,nodev","tmpfs",root/"tmp")
    d("deps")
    attach(p["toolchain_root"],"/toolchain")
    # The exact staged source snapshot is bound read-only.
    attach(verify_snapshot(p,root.parent),"/src")
    if args.kind=="smoke":
        attach(root.parent/"fixture","/fixture")
    libs=[]
    for pkg in p["packages"]:
        if pkg["minimum_olean_count"]:
            rel="/deps/"+pkg["name"]
            attach(pkg["build_path"],rel)
            libs.append(rel)
    d("out")
    mnt("--bind",out,root/"out")
    mnt("-o","remount,bind,rw,nosuid,nodev",root/"out")
    d(".oldroot")
    pivot=shutil.which("pivot_root",path=CLEAN_ENV["PATH"])
    need(pivot is not None,"pivot_root unavailable")
    # pivot_root changes the current namespace only. Detach the old root.
    os.chdir(root)
    call([pivot,".",".oldroot"])
    os.chdir("/")
    call(["/usr/bin/umount","-l","/.oldroot"])
    pathlib.Path("/.oldroot").rmdir()
    mnt("-o","remount,bind,ro,nosuid,nodev","/")
    need(bool(os.statvfs("/").f_flag & os.ST_RDONLY),"root per-mount read-only flag missing")
    os.chdir("/src")
    env={"PATH":"/toolchain/bin:/usr/bin","HOME":"/tmp","TMPDIR":"/tmp","LC_ALL":"C",
         "LEAN_PATH":":".join(["/out"]+libs)}
    prefix=["/usr/bin/setpriv","--no-new-privs","--bounding-set=-all","--inh-caps=-all","--ambient-caps=-all","--"]
    if args.kind=="smoke":
        command=["/usr/bin/python3","-I","-c",SMOKE,*libs]
    else:
        # Parent dispatch already checked exact activation before creating this
        # namespace. Recheck the immutable release gate here, after pivot.
        need(WORK_ENABLED,"compiler disabled in this release")
        need(args.module in COMPILE_MODULES,"module not approved for this repair")
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024*1024,64*1024*1024))
        m=args.module
        command=["/toolchain/bin/lean","--root=/src","-DwarningAsError=true",
                 "-o","/out/"+m+".olean","-i","/out/"+m+".ilean","/src/"+m+".lean"]
    # Only stdio survives exec; do not inherit a relay socket or host descriptors.
    os.closerange(3,os.sysconf("SC_OPEN_MAX"))
    os.execve(prefix[0],prefix+command,env)

def sandbox_attempt(kind, module=None, job=None):
    need(kind=="smoke" or (WORK_ENABLED and kind=="compile" and module in COMPILE_MODULES),
         "compiler disabled or invalid module")
    p=profile()
    if kind=="compile": authorization()
    if job is None:
        job=pathlib.Path(tempfile.mkdtemp(prefix="smoke-",dir=OUTPUT))
    need(job.parent==OUTPUT and not job.is_symlink(),"candidate outside fixed lane")
    snapshot(p,job)
    root=job/"root"
    out=job/"out"
    root.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    if kind=="smoke":
        fixture=job/"fixture"
        fixture.mkdir(exist_ok=False)
        (fixture/"marker").write_text("synthetic only\n")
    outside=ns()
    argv=["/usr/bin/unshare","--user","--map-root-user","--mount","--propagation","private",
          "--net","--pid","--fork","--kill-child","--ipc","--",
          "/usr/bin/python3","-I",str(SELF),"child","--kind",kind,
          "--root",str(root),"--output",str(out),"--outer-ns",json.dumps(outside)]
    if module: argv += ["--module",module]
    t=time.monotonic()
    if kind=="compile":
        log=job/("compile-"+module+".log")
        with log.open("xb") as f:
            proc=subprocess.Popen(argv,stdout=f,stderr=subprocess.STDOUT,env=CLEAN_ENV,
                                  stdin=subprocess.DEVNULL,close_fds=True)
            try: rc=proc.wait(timeout=600)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=15)
                rc=124
        return {"module":module,"returncode":rc,"elapsed_seconds":round(time.monotonic()-t,3),
                "log_path":str(log),"log_bytes":log.stat().st_size,
                "compiler_argv":["/toolchain/bin/lean","--root=/src","-DwarningAsError=true","-o","/out/"+module+".olean","-i","/out/"+module+".ilean","/src/"+module+".lean"]}
    q=subprocess.run(argv,capture_output=True,timeout=180,env=CLEAN_ENV)
    need(q.returncode==0,"sandbox child failed: "+q.stderr.decode(errors="replace")[-2000:])
    result=json.loads(q.stdout)
    good=(all(result["read_only_mounts"].values()) and result["root_read_only"]
          and result["synthetic_write_rejected"] and result["fresh_output_writable"]
          and result["network_namespace"]!=outside["net"] and result["pid_namespace"]!=outside["pid"]
          and set(result["network_interfaces"])<= {"lo"} and
          all(int(result["capability_state"][k],16)==0 for k in ("CapEff","CapPrm","CapBnd"))
          and result["capability_state"]["NoNewPrivs"]=="1"
          and not any(result[k] for k in ("runner_home_visible","root_home_visible","old_root_visible","runner_token_visible"))
          and result["mathlib_present"] and result["pinned_source_present"]
          and not os.path.ismount(root) and not (job/"fixture/forbidden-write").exists())
    need(good,"sandbox isolation checks failed")
    result.update(status="NETCUP_ROOTLESS_CACHED_MODE_SMOKE_PASS",elapsed_seconds=round(time.monotonic()-t,3),
                  lean_execution="NONE",compiler_enabled=False,source_inventory_digest=SOURCE_DIGEST,
                  plan_git_blob=PLAN_BLOB,scope="FIXED_REVIEWED_SOURCE_ONLY")
    (job/"receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    return result

def load_state():
    if not STATE.exists(): return {"request_id":RID,"status":"IDLE"}
    s=json.loads(read_regular(STATE,MAX))
    need(s.get("request_id")==RID and s.get("status") in
         ("IDLE","RUNNING","PASS","FAILED","INTERRUPTED"),"invalid persisted request state")
    return s

def public_state(s):
    return {k:s[k] for k in ("request_id","status","classification","started_unix",
                             "completed_unix","failure_kind","result_sha256") if k in s}

def result_files(s):
    name=s.get("job_directory")
    need(isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"invalid result directory")
    job=OUTPUT/name
    need(job.is_dir() and not job.is_symlink(),"result directory missing")
    raw=read_regular(job/"result.json",MAX)
    need(hashlib.sha256(raw).hexdigest()==s.get("result_sha256"),"result hash mismatch")
    r=json.loads(raw)
    need(r.get("schema")=="netcup-cached-module-work-result-v1" and
         r.get("request_id")==RID and r.get("plan_git_blob")==PLAN_BLOB and
         r.get("source_inventory_digest")==SOURCE_DIGEST and r.get("hostname")==HOST and
         r.get("status")==s["status"] and r.get("classification")==s.get("classification") and
         r.get("finalized") is False and r.get("published") is False,
         "result identity mismatch")
    log=read_regular(job/"combined.log",MAX_LOG)
    need(hashlib.sha256(log).hexdigest()==r.get("combined_log_sha256"),"diagnostic hash mismatch")
    return r,log

def run_work():
    # This function is reached only from the independently running service
    # after exact authorization. There is no caller-supplied executable/path.
    job=None
    started=time.monotonic()
    records=[]
    reused=[]
    failure=None
    status="FAILED"
    log=bytearray()
    a=None
    p=None
    try:
        a=authorization()
        p=profile()
        job=pathlib.Path(tempfile.mkdtemp(prefix="work-",dir=OUTPUT))
        snapshot(p,job)
        reused.append(seed_reused_module(p,job))
        log.extend(b"\n===== Statements =====\nHASH_VERIFIED_REUSE (no Lean invocation)\n")
        smoke=sandbox_attempt("smoke")
        need(smoke.get("status")=="NETCUP_ROOTLESS_CACHED_MODE_SMOKE_PASS","pre-work isolation smoke blocked")
        for module in COMPILE_MODULES:
            entry=sandbox_attempt("compile",module,job)
            path=pathlib.Path(entry.pop("log_path"))
            records.append(entry)
            log.extend(("\n===== "+module+" =====\n").encode())
            # Bound the exported log, preserving failure rather than
            # accepting a truncated diagnostic as a work pass.
            with path.open("rb") as f:
                allowed=max(0,MAX_LOG-len(log)-1024)
                part=f.read(allowed+1)
            if len(part)>allowed:
                log.extend(part[:allowed])
                raise RuntimeError("compiler diagnostic limit exceeded")
            log.extend(part)
            if entry["returncode"]!=0:
                raise RuntimeError("compiler failed at "+module)
            for ext in (".olean",".ilean"):
                f=job/"out"/(module+ext)
                need(f.is_file() and not f.is_symlink() and f.stat().st_size>0,
                     "missing compiled member: "+f.name)
        verify_snapshot(p,job)
        verify_reused_module(p,job)
        profile()
        status="PASS"
    except (OSError,RuntimeError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        failure=type(e).__name__+": "+str(e)[:500]
        log.extend(("\nWORK_BLOCKED: "+failure+"\n").encode()[:max(0,MAX_LOG-len(log))])
    with LOCK:
        state=load_state()
        need(state["status"]=="RUNNING","unexpected state at worker completion")
        if job is None:
            job=pathlib.Path(tempfile.mkdtemp(prefix="work-",dir=OUTPUT))
        (job/"combined.log").write_bytes(log)
        inventory={}
        try:
            out=job/"out"
            if out.exists():
                files=sorted(out.iterdir())
                need(len(files)<=64,"unexpected binary inventory size")
                for f in files:
                    need(f.is_file() and not f.is_symlink(),"unexpected output member")
                    inventory[f.name]={"sha256":digest(f),"bytes":f.stat().st_size}
        except (OSError,RuntimeError) as e:
            status="FAILED"
            failure="BINARY_INVENTORY_BLOCKED: "+str(e)[:500]
        classification="NETCUP_WORK_PASS" if status=="PASS" else "NETCUP_WORK_FAILED"
        r={"schema":"netcup-cached-module-work-result-v1","request_id":RID,
           "hostname":HOST,"status":status,"classification":classification,
           "source_inventory_digest":SOURCE_DIGEST,"plan_git_blob":PLAN_BLOB,
           "worker_git_blob":blob(SELF),"source_mode":(p or {}).get("source_mode"),
           "source_commit":(p or {}).get("source_commit"),
           "toolchain":(p or {}).get("toolchain"),"compiler_sha256":(p or {}).get("lean_executable_sha256"),
           "provider_commit":(a or {}).get("provider_commit"),
           "downstream_sync_commit":(a or {}).get("downstream_sync_commit"),
           "host_manager_ancestry":LAUNCH_ANCESTRY,
           "exact_source_file_hashes":(p or {}).get("source_inventory_sha256"),
           "dependency_package_revisions":{x["name"]:x["revision"] for x in (p or {}).get("packages",[])},
           "compiler_commands":records,"reused_modules":reused,"binary_inventory":inventory,
           "failure_kind":failure,"combined_log_sha256":hashlib.sha256(log).hexdigest(),
           "elapsed_seconds":round(time.monotonic()-started,3),
           "lake_update":False,"lake_build":False,"cache_restore":False,
           "dependency_content_full_audit":False,"audit_log_reviewed":False,
           "upstream_witness_admitted":False,"finalized":False,"published":False,
           "classification_ceiling":"NETCUP_WORK_PASS"}
        atomic(job/"result.json",r)
        state.update(status=status,classification=classification,failure_kind=failure,
                     completed_unix=int(time.time()),job_directory=job.name,
                     result_sha256=digest(job/"result.json"))
        atomic(STATE,state)

def handle(req):
    need(isinstance(req,dict),"object request required")
    op=req.get("operation")
    need(op in ("health","smoke","submit","status","result","diagnostics"),"operation not allowed")
    fields={"operation"} if op in ("health","smoke") else {"operation","request_id"}
    if op=="submit": fields|={"plan_git_blob","source_inventory_digest"}
    if op=="diagnostics": fields|={"offset","limit"}
    need(set(req)==fields,"unexpected request fields")
    if op not in ("health","smoke"): need(req.get("request_id")==RID,"request ID mismatch")
    with LOCK:
        s=load_state()
        if op=="health":
            return {"status":"OK","service":"NETCUP_ROOTLESS_CACHED_WORK_AUTHORIZED_V2",
                    "host":HOST,"pid":os.getpid(),"uid":UID,"compiler_enabled":WORK_ENABLED,
                    "plan_git_blob":PLAN_BLOB,"source_inventory_digest":SOURCE_DIGEST,
                    "legacy_service_changed":False,"request_state":public_state(s),
                    "worker_git_blob":blob(SELF),"provider_commit":APPROVED_PROVIDER_PIN,
                    "downstream_sync_commit":APPROVED_DOWNSTREAM_SYNC,"host_manager_ancestry":LAUNCH_ANCESTRY,
                    "classification_ceiling":"NETCUP_WORK_PASS","finalization_supported":False}
        if op=="smoke":
            need(s["status"]!="RUNNING","worker busy")
            return sandbox_attempt("smoke")
        if op=="status": return public_state(s)
        if op=="submit":
            need(req["plan_git_blob"]==PLAN_BLOB and req["source_inventory_digest"]==SOURCE_DIGEST,
                 "candidate identity mismatch")
            if not WORK_ENABLED:
                return {"status":"BLOCKED","reason":"COMPILATION_DISABLED_IN_THIS_RELEASE",
                        "request_id":RID,"compiler_enabled":False}
            authorization()
            if s["status"]!="IDLE": return public_state(s)
            s={"request_id":RID,"status":"RUNNING","started_unix":int(time.time())}
            atomic(STATE,s)
            threading.Thread(target=run_work,daemon=True).start()
            return public_state(s)
        need(s["status"] in ("PASS","FAILED") and "job_directory" in s,"result unavailable")
        r,log=result_files(s)
        if op=="result": return r
        offset,limit=req["offset"],req["limit"]
        need(type(offset) is int and type(limit) is int and 0<=offset<=len(log) and
             1<=limit<=65536,"invalid diagnostic range")
        chunk=log[offset:offset+limit]
        return {"request_id":RID,"offset":offset,"next_offset":offset+len(chunk),
                "total_bytes":len(log),"combined_log_sha256":r["combined_log_sha256"],
                "base64":base64.b64encode(chunk).decode("ascii")}

def host_manager_ancestry():
    p=os.getppid()
    chain=[]
    for _ in range(24):
        if p<=0: break
        d=pathlib.Path("/proc")/str(p)
        try:
            comm=(d/"comm").read_text().strip()
            s=(d/"stat").read_text()
            parent=int(s[s.rfind(")")+2:].split()[1])
        except (OSError,ValueError,IndexError): break
        chain.append({"pid":p,"comm":comm})
        if p==1: break
        p=parent
    need(any(x["comm"].lower() in ("cron","crond") for x in chain),"host cron manager ancestry required")
    return chain

def serve():
    global LAUNCH_ANCESTRY
    need(socket.gethostname()==HOST and os.getuid()==UID,"wrong host/account")
    LAUNCH_ANCESTRY=host_manager_ancestry()
    authorization()
    need(not os.getenv("GITHUB_ACTIONS") and not os.getenv("RUNNER_TRACKING_ID"),
         "independent service only")
    checked_dir(LANE)
    checked_dir(OUTPUT)
    profile()
    fd=os.open(LANE/"service.lock",os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if SOCK.exists():
        need(SOCK.is_socket() and SOCK.lstat().st_uid==UID,"unexpected socket path")
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as test:
            test.settimeout(1)
            try: test.connect(str(SOCK))
            except ConnectionRefusedError: SOCK.unlink()
            else: raise RuntimeError("live socket exists")
    s=load_state()
    if s["status"]=="RUNNING":
        s.update(status="INTERRUPTED",classification="NETCUP_WORK_FAILED",
                 failure_kind="SERVICE_RESTART_NO_AUTORETRY",completed_unix=int(time.time()))
        atomic(STATE,s)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        server.bind(str(SOCK))
        os.chmod(SOCK,0o600)
        server.listen(4)
        while True:
            conn,_=server.accept()
            with conn:
                conn.settimeout(10)
                try:
                    _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                    need(uid==UID,"wrong peer")
                    with conn.makefile("rb") as f: raw=f.readline(4097)
                    need(len(raw)<=4096 and raw.endswith(b"\n"),"request frame rejected")
                    r=handle(json.loads(raw))
                except (OSError,RuntimeError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
                    r={"status":"BLOCKED","failure_kind":type(e).__name__,"reason":str(e)[:2000]}
                try: conn.sendall((json.dumps(r,sort_keys=True)+"\n").encode())
                except OSError: pass

def client(op,**extra):
    req={"operation":op,**extra}
    if op not in ("health","smoke"): req["request_id"]=RID
    if op=="submit": req.update(plan_git_blob=PLAN_BLOB,source_inventory_digest=SOURCE_DIGEST)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(240 if op=="smoke" else 30)
        s.connect(str(SOCK))
        s.sendall((json.dumps(req)+"\n").encode())
        with s.makefile("rb") as f: raw=f.readline(MAX+1)
    need(len(raw)<=MAX and raw.endswith(b"\n"),"bad response")
    return json.loads(raw)

def retrieve(dest):
    r=client("result")
    need(r.get("request_id")==RID and r.get("plan_git_blob")==PLAN_BLOB and
         r.get("source_inventory_digest")==SOURCE_DIGEST,"result unavailable or mismatched")
    log=bytearray()
    expected=r["combined_log_sha256"]
    while True:
        c=client("diagnostics",offset=len(log),limit=65536)
        need(c.get("offset")==len(log) and c.get("combined_log_sha256")==expected,
             "diagnostic identity mismatch")
        part=base64.b64decode(c["base64"],validate=True)
        log.extend(part)
        need(len(log)<=MAX_LOG and c["next_offset"]==len(log),"diagnostic range mismatch")
        if len(log)==c["total_bytes"]: break
        need(part and len(log)<c["total_bytes"],"incomplete diagnostic stream")
    need(hashlib.sha256(log).hexdigest()==expected,"diagnostic hash mismatch")
    dest.mkdir(parents=True,exist_ok=False)
    atomic(dest/"result.json",r)
    (dest/"combined.log").write_bytes(log)
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="role",required=True)
    sub.add_parser("serve")
    c=sub.add_parser("client")
    c.add_argument("operation",choices=("health","smoke","submit","status","retrieve"))
    c.add_argument("--out",type=pathlib.Path)
    ch=sub.add_parser("child")
    ch.add_argument("--kind",choices=("smoke","compile"),required=True)
    ch.add_argument("--root",required=True)
    ch.add_argument("--output",required=True)
    ch.add_argument("--outer-ns",required=True)
    ch.add_argument("--module",choices=MODULES)
    args=p.parse_args()
    need(socket.gethostname()==HOST,"wrong host")
    if args.role=="serve": serve()
    elif args.role=="client":
        if args.operation=="retrieve":
            need(args.out is not None,"--out required")
            r=retrieve(args.out)
        else: r=client(args.operation)
        print(json.dumps(r,sort_keys=True))
    else:
        if args.kind=="compile": authorization()
        child(args)
if __name__=="__main__":
    main()
