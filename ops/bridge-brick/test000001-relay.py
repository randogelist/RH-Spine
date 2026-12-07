#!/usr/bin/env python3
"""Fixed TEST000001 work-only broker, socket-activated outside GitHub Actions."""
import base64
import hashlib
import json
import os
import pathlib
import re
import socket
import stat
import struct
import subprocess
import tempfile
import threading
import time

HOST="v2202607376101477840"
RID="FD-FC-PGRH-WORK-0001"
PLAN="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
SOURCE="f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc"
OLD_PIN="911540d4d2909ed1a99291b609a07e242167a61a"
ROOT=pathlib.Path("/var/lib/netcup-spine-worker/TEST000001")
STATE=ROOT/"relay-state.json"
CONFIG=pathlib.Path("/etc/netcup-spine-worker/TEST000001.json")
WORKER="/usr/local/libexec/netcup-spine-worker/cached-test000001-worker.py"
MAX_LOG=32*1024*1024
MAX_JSON=1024*1024
LOCK=threading.RLock()

def need(ok,msg):
    if not ok: raise ValueError(msg)

def read_regular(path,limit):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size<=limit,"invalid file type/size")
        data=f.read(limit+1)
        need(len(data)<=limit,"file too large")
        return data

def atomic(path,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()
    fd,tmp=tempfile.mkstemp(prefix=".relay-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
        d=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
        try: os.fsync(d)
        finally: os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def config():
    for path in (CONFIG,CONFIG.parent):
        s=path.lstat()
        need(s.st_uid==0 and not(s.st_mode&0o022) and not path.is_symlink(),"untrusted activation")
    a=json.loads(read_regular(CONFIG,MAX_JSON))
    need(a.get("schema")=="netcup-cached-work-activation-v1" and
         a.get("worker_uid")==os.getuid() and os.getuid()!=0 and
         a.get("worker_account")=="netcup-spine-worker" and
         a.get("plan_git_blob")==PLAN and a.get("source_inventory_digest")==SOURCE,
         "activation identity mismatch")
    return a

def authorized(a):
    pin=a.get("adopted_provider_commit")
    return (a.get("enabled") is True and isinstance(pin,str) and
        re.fullmatch(r"[0-9a-f]{40}",pin) is not None and pin!=OLD_PIN and
        a.get("downstream_provider_commit")==pin and
        all(a.get(k) is True for k in ("provider_sync_reviewed","isolation_reviewed","work_request_authorized")))

def load_state():
    if not STATE.exists():
        return {"status":"IDLE","request_id":RID}
    s=json.loads(read_regular(STATE,MAX_JSON))
    need(s.get("request_id")==RID,"state identity mismatch")
    return s

def public_state(s):
    return {k:s[k] for k in ("request_id","status","classification","started_unix",
            "completed_unix","result_sha256","failure_kind") if k in s}

def result_files(s):
    # Only a result written by the fixed worker, never a caller-supplied path.
    name=s.get("job_directory","")
    need(isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"invalid job name")
    d=ROOT/name
    meta=d.lstat()
    need(stat.S_ISDIR(meta.st_mode) and meta.st_uid==os.getuid(),"invalid job directory")
    result=read_regular(d/"result.json",MAX_JSON)
    log=read_regular(d/"combined.log",MAX_LOG)
    r=json.loads(result)
    need(r.get("request_id")==RID and r.get("plan_git_blob")==PLAN and
         r.get("source_inventory_digest")==SOURCE and r.get("hostname")==HOST and
         r.get("finalized") is False and r.get("published") is False,
         "worker result identity mismatch")
    need(hashlib.sha256(log).hexdigest()==r.get("combined_log_sha256"),"log hash mismatch")
    return r,result,log

def worker_run():
    try:
        p=subprocess.run(["/usr/bin/python3","-I",WORKER],capture_output=True,
           timeout=1900,env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent"})
        # Worker stdout is a small machine-readable receipt, not a shell command.
        need(len(p.stdout)<=MAX_JSON,"oversized worker response")
        summary=json.loads(p.stdout)
        path=pathlib.Path(summary["result_path"])
        need(path.name=="result.json" and path.parent.parent==ROOT,"unexpected result path")
        s=load_state()
        s["job_directory"]=path.parent.name
        r,raw,log=result_files(s)
        need(r["status"] in ("PASS","FAILED"),"unexpected compiler result")
        expected="NETCUP_WORK_PASS" if r["status"]=="PASS" else "NETCUP_WORK_FAILED"
        need(r.get("classification")==expected and (p.returncode==0)==(r["status"]=="PASS"),
             "worker exit/status mismatch")
        if r["status"]=="PASS":
            cmds=r.get("compiler_commands",[])
            need([c.get("module") for c in cmds]==["Statements","ConditionalSpine","Audit"]
                 and all(c.get("returncode")==0 for c in cmds),"missing compiler step")
            need(all(re.fullmatch(r"[0-9a-f]{64}",r.get("binary_inventory",{}).get(m+e,""))
                 for m in ("Statements","ConditionalSpine","Audit") for e in (".olean",".ilean")),
                 "incomplete binary inventory")
        s.update(status=r["status"],classification=expected,
                 completed_unix=int(time.time()),result_sha256=hashlib.sha256(raw).hexdigest())
        with LOCK: atomic(STATE,s)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        with LOCK:
            s=load_state()
            s.update(status="FAILED",classification="NETCUP_WORK_FAILED",
                     failure_kind=type(e).__name__,completed_unix=int(time.time()))
            atomic(STATE,s)

def handle(req):
    need(isinstance(req,dict),"request object required")
    op=req.get("operation")
    need(op in ("health","smoke","status","submit","result","diagnostics"),"operation not allowed")
    expected={"operation"} if op in ("health","smoke") else {"operation","request_id"}
    if op=="submit": expected|={"plan_git_blob","source_inventory_digest"}
    if op=="diagnostics": expected|={"offset","limit"}
    need(set(req)==expected,"unexpected request fields")
    if op not in ("health","smoke"): need(req.get("request_id")==RID,"request ID not authorized")
    with LOCK:
        a=config()
        s=load_state()
        if op=="health":
            return {"status":"OK","host":HOST,"service":"TEST000001_WORK_RELAY_V1",
                    "activation_enabled":authorized(a),"request_state":public_state(s),
                    "classification_ceiling":"NETCUP_WORK_PASS","finalization_supported":False,
                    "publication_supported":False}
        if op=="smoke":
            need(not a.get("enabled") and s["status"]=="IDLE","smoke requires inactive idle profile")
            p=subprocess.run(["/usr/bin/python3","-I",WORKER,"--smoke-only"],capture_output=True,
                  timeout=180,env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent"})
            need(p.returncode==0 and len(p.stdout)<=MAX_JSON,"synthetic worker smoke blocked")
            r=json.loads(p.stdout)
            need(r.get("status")=="NETCUP_DEDICATED_WORKER_SMOKE_PASS" and
                 r.get("lean_execution")=="NONE" and r.get("source_inventory_digest")==SOURCE,
                 "smoke receipt mismatch")
            return r
        if op=="status": return public_state(s)
        if op=="submit":
            need(req["plan_git_blob"]==PLAN and req["source_inventory_digest"]==SOURCE,"candidate pin mismatch")
            # No arbitrary source, executable, command, filesystem path or extra work.
            if not authorized(a):
                return {"status":"BLOCKED","reason":"SERVER_ACTIVATION_DISABLED",
                        "request_id":RID,"classification_ceiling":"TRANSPORT_ONLY"}
            if s["status"]!="IDLE": return public_state(s)
            s={"status":"RUNNING","request_id":RID,"started_unix":int(time.time())}
            atomic(STATE,s)
            threading.Thread(target=worker_run,daemon=True).start()
            return public_state(s)
        need(s["status"] in ("PASS","FAILED") and "job_directory" in s,"result unavailable")
        r,raw,log=result_files(s)
        need(hashlib.sha256(raw).hexdigest()==s.get("result_sha256"),"result changed")
        if op=="result": return r
        offset,limit=req["offset"],req["limit"]
        need(type(offset) is int and type(limit) is int and 0<=offset<=len(log) and 1<=limit<=65536,"invalid diagnostic range")
        chunk=log[offset:offset+limit]
        return {"request_id":RID,"offset":offset,"next_offset":offset+len(chunk),
                "total_bytes":len(log),"combined_log_sha256":r["combined_log_sha256"],
                "base64":base64.b64encode(chunk).decode("ascii")}

def main():
    need(socket.gethostname()==HOST and os.getuid()!=0,"wrong worker host/identity")
    need(not os.getenv("GITHUB_ACTIONS") and not os.getenv("RUNNER_TRACKING_ID"),"not an independent service")
    config()
    need(os.getenv("LISTEN_PID")==str(os.getpid()) and os.getenv("LISTEN_FDS")=="1","systemd socket required")
    # On service restart, never repeat an interrupted request automatically.
    s=load_state()
    if s["status"]=="RUNNING":
        s.update(status="INTERRUPTED",classification="NETCUP_WORK_FAILED",
                 failure_kind="SERVICE_RESTART",completed_unix=int(time.time()))
        atomic(STATE,s)
    server=socket.socket(fileno=3)
    while True:
        conn,_=server.accept()
        with conn:
            conn.settimeout(15)
            try:
                _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                need(uid==1001,"unauthorized peer")
                with conn.makefile("rb") as stream:
                    raw=stream.readline(4097)
                need(len(raw)<=4096 and raw.endswith(b"\n"),"invalid request framing")
                result=handle(json.loads(raw))
            except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
                result={"status":"BLOCKED","failure_kind":type(e).__name__}
            try:
                conn.sendall((json.dumps(result,sort_keys=True)+"\n").encode())
            except OSError:
                pass

if __name__=="__main__":
    main()
