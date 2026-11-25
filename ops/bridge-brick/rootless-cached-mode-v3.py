#!/usr/bin/env python3
"""Fixed cached-mode sidecar candidate. Trusted TEST000001 source only.

The running v0.2 gateway is not changed. The initial sidecar is intentionally
disabled for compilation. Smoke uses Python only in a private root filesystem.
This is not a general untrusted-code sandbox or a final receipt authority.
"""
import argparse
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
import time

HOST = "v2202607376101477840"
UID = 1001
PLAN_BLOB = "7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
SOURCE_DIGEST = "f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc"
RID = "FD-FC-PGRH-WORK-0001"
LANE = pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-v3")
SELF = pathlib.Path(__file__).resolve()
SOCK = LANE / "relay.sock"
PLAN = LANE / "plan.json"
OUTPUT = LANE / "attempts"
# This constant is deliberately false in the deployed infrastructure candidate.
# Changing it requires separately authorized source/policy review and a new
# installation. There is no network/relay operation that changes it.
WORK_ENABLED = False
MODULES = ("Statements", "ConditionalSpine", "Audit")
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
         p["source_inventory_digest"]==SOURCE_DIGEST and tuple(p["modules"])==MODULES,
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
    attach(p["source_root"],"/src")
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
        need(WORK_ENABLED,"compiler disabled in this release")
        need(args.module in MODULES,"module not approved")
        m=args.module
        command=["/toolchain/bin/lean","--root=/src","-DwarningAsError=true",
                 "-o","/out/"+m+".olean","-i","/out/"+m+".ilean","/src/"+m+".lean"]
    # Only stdio survives exec; do not inherit a relay socket or host descriptors.
    os.closerange(3,os.sysconf("SC_OPEN_MAX"))
    os.execve(prefix[0],prefix+command,env)

def sandbox_attempt(kind, module=None, job=None):
    need(kind=="smoke" or (WORK_ENABLED and kind=="compile" and module in MODULES),
         "compiler disabled or invalid module")
    if job is None:
        job=pathlib.Path(tempfile.mkdtemp(prefix="smoke-",dir=OUTPUT))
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
    q=subprocess.run(argv,capture_output=True,timeout=180 if kind=="smoke" else 600,env=CLEAN_ENV)
    if kind=="compile": return q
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

def serve():
    need(socket.gethostname()==HOST and os.getuid()==UID,"wrong host/account")
    need(not os.getenv("GITHUB_ACTIONS") and not os.getenv("RUNNER_TRACKING_ID"),
         "independent service only")
    checked_dir(LANE)
    checked_dir(OUTPUT)
    profile()
    need(not SOCK.exists(),"socket already exists; inspect before restart")
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.bind(str(SOCK))
        os.chmod(SOCK,0o600)
        s.listen(4)
        while True:
            conn,_=s.accept()
            with conn:
                conn.settimeout(10)
                try:
                    _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                    need(uid==UID,"wrong peer")
                    with conn.makefile("rb") as f: raw=f.readline(4097)
                    need(len(raw)<=4096 and raw.endswith(b"\n"),"request frame rejected")
                    req=json.loads(raw)
                    need(isinstance(req,dict) and set(req)=={"operation"},"unexpected request")
                    op=req["operation"]
                    if op=="health":
                        r={"status":"OK","service":"NETCUP_ROOTLESS_CACHED_MODE_V3",
                           "host":HOST,"pid":os.getpid(),"uid":UID,"compiler_enabled":WORK_ENABLED,
                           "plan_git_blob":PLAN_BLOB,"source_inventory_digest":SOURCE_DIGEST,
                           "legacy_service_changed":False,"classification_ceiling":"INFRASTRUCTURE_ONLY"}
                    elif op=="smoke":
                        r=sandbox_attempt("smoke")
                    else:
                        r={"status":"BLOCKED","reason":"WORK_MODE_DISABLED_OR_OPERATION_NOT_ALLOWED",
                           "compiler_enabled":False}
                except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError) as e:
                    r={"status":"BLOCKED","failure_kind":type(e).__name__,"reason":str(e)[:2500]}
                try: conn.sendall((json.dumps(r,sort_keys=True)+"\n").encode())
                except OSError: pass

def client(op):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(240)
        s.connect(str(SOCK))
        s.sendall((json.dumps({"operation":op})+"\n").encode())
        with s.makefile("rb") as f: raw=f.readline(MAX+1)
    need(len(raw)<=MAX and raw.endswith(b"\n"),"bad response")
    r=json.loads(raw)
    print(json.dumps(r,sort_keys=True))
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="role",required=True)
    sub.add_parser("serve")
    c=sub.add_parser("client")
    c.add_argument("operation",choices=("health","smoke","submit"))
    ch=sub.add_parser("child")
    ch.add_argument("--kind",choices=("smoke","compile"),required=True)
    ch.add_argument("--root",required=True)
    ch.add_argument("--output",required=True)
    ch.add_argument("--outer-ns",required=True)
    ch.add_argument("--module",choices=MODULES)
    args=p.parse_args()
    need(socket.gethostname()==HOST,"wrong host")
    if args.role=="serve": serve()
    elif args.role=="client": client(args.operation)
    else: child(args)
if __name__=="__main__":
    main()
