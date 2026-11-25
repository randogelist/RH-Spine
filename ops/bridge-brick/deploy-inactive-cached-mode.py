#!/usr/bin/env python3
"""Deploy an inactive, same-UID cached-mode test sidecar. No compiler execution."""
import ast
import hashlib
import json
import os
import pathlib
import socket
import stat
import subprocess
import sys
import time

HOST="v2202607376101477840"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-v2")
NAME="rootless-cached-mode-v2.py"
SRC=pathlib.Path("ops/bridge-brick")/NAME
PLAN=pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json")
PLAN_BLOB="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def directory(p):
    p.mkdir(mode=0o700,exist_ok=True)
    s=p.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==1001 and not s.st_mode&0o077,
         "unsafe lane directory "+str(p))
def write_exact(p,data):
    if not p.exists():
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid==1001 and not s.st_mode&0o222 and p.read_bytes()==data,
         "existing installed file mismatch; stop for review")
def client(inst,op):
    p=subprocess.run(["/usr/bin/python3","-I",str(inst),"client",op],
      capture_output=True,text=True,check=True,timeout=250,
      env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent"})
    return json.loads(p.stdout)
def main():
    need(socket.gethostname()==HOST and os.getuid()==1001 and os.getenv("GITHUB_ACTIONS")=="true","wrong relay")
    data=SRC.read_bytes()
    tree=ast.parse(data.decode())
    disabled=[x for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="WORK_ENABLED" for t in x.targets)]
    need(len(disabled)==1 and ast.literal_eval(disabled[0].value) is False,"work must stay disabled")
    plan=PLAN.read_bytes()
    need(blob(plan)==PLAN_BLOB,"plan mismatch")
    directory(LANE.parent)
    directory(LANE)
    directory(LANE/"attempts")
    inst=LANE/NAME
    write_exact(inst,data)
    write_exact(LANE/"plan.json",plan)
    sock=LANE/"relay.sock"
    # Never stop or replace the existing v0.2 gateway. Start the separate
    # inactive sidecar only if its socket does not already exist.
    started=False
    child=None
    if not sock.exists():
        with (LANE/"service.log").open("ab") as f:
            child=subprocess.Popen(["/usr/bin/python3","-I",str(inst),"serve"],
                stdin=subprocess.DEVNULL,stdout=f,stderr=f,start_new_session=True,
                close_fds=True,env={"PATH":"/usr/bin:/bin","HOME":"/home/ghrunner","LC_ALL":"C","RUNNER_TRACKING_ID":""})
        started=True
        for _ in range(90):
            if sock.exists() or child.poll() is not None: break
            time.sleep(0.5)
    need(sock.is_socket(),"sidecar socket missing")
    health=client(inst,"health")
    need(health.get("status")=="OK" and health.get("compiler_enabled") is False and
         health.get("plan_git_blob")==PLAN_BLOB and health.get("service")=="NETCUP_ROOTLESS_CACHED_MODE_V2","wrong or active sidecar")
    rejected=client(inst,"submit")
    need(rejected.get("status")=="BLOCKED","inactive submission not rejected")
    smoke=client(inst,"smoke")
    report={"schema":"netcup-cached-mode-deployment-v1","status":
            "ROOTLESS_CACHED_MODE_SIDECAR_SMOKE_PASS" if smoke.get("status")=="NETCUP_ROOTLESS_CACHED_MODE_SMOKE_PASS" else "ROOTLESS_CACHED_MODE_SMOKE_BLOCKED",
            "control_commit":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],
            "host":HOST,"installed_path":str(inst),"installed_git_blob":blob(data),
            "sidecar_started":started,"health":health,"disabled_submit":rejected,"smoke":smoke,
            "legacy_gateway_changed":False,"compiler_enabled":False,"provider_sync":False,
            "restart_after_reboot_verified":False,"post_job_liveness_verified":False,
            "same_uid_outer_service":True,"lean_execution":"NONE","lake_execution":"NONE",
            "dependency_rebuilds":0,"evidence_promotion":"NONE"}
    out=pathlib.Path("ci-results/netcup-cached-mode-sidecar")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
    need(report["status"]=="ROOTLESS_CACHED_MODE_SIDECAR_SMOKE_PASS","sidecar smoke did not pass")
if __name__=="__main__": main()
