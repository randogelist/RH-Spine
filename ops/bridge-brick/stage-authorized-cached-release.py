#!/usr/bin/env python3
"""Provision fixed host-managed service registration; do not start or submit it."""
import ast, hashlib, json, os, pathlib, socket, stat, subprocess
HOST="v2202607376101477840"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v1")
PROVIDER="907982e75e97f285a5461cba0ed2511122698be6"
SYNC="9157e5ed0146b2fde57c61c5d6c4813791cef047"
FILES=[
 ("ops/bridge-brick/rootless-cached-work-authorized-v1.py","rootless-cached-work-authorized-v1.py","466a481f1dd07785bdaf7fef422c077f5750fe7a"),
 ("ops/bridge-brick/ensure-authorized-cached-work-service.py","ensure-host-service.py","c675494ee18682babf03e1310b62e58b5c642553"),
 ("relay-candidates/FD-FC-PGRH/TEST000001/authorization-v1.json","authorization.json","46cdfc89aaed9f0546be262e2ec0fb21992e3345"),
 ("relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json","plan.json","7e5fc928fee50d2079a7eefa7b3065f8c1f5377e")
]
BEGIN="# BEGIN NETCUP FIXED FD-FC-PGRH-WORK-0001 HOST SERVICE"
END="# END NETCUP FIXED FD-FC-PGRH-WORK-0001 HOST SERVICE"
ENTRY="* * * * * /usr/bin/python3 -I "+str(LANE/"ensure-host-service.py")+" >> "+str(LANE/"manager.log")+" 2>&1"

def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def blob(x):
    return hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()
def directory(p):
    p.mkdir(mode=0o700,exist_ok=True)
    s=p.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==1001 and not s.st_mode&0o077,"unsafe lane")
def install(path,data):
    if not path.exists():
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid==1001 and not s.st_mode&0o222 and path.read_bytes()==data,"installed release mismatch")
def main():
    need(socket.gethostname()==HOST and os.getuid()==1001 and os.getenv("GITHUB_ACTIONS")=="true","wrong provisioning host")
    for d in (LANE.parent,LANE,LANE/"attempts"): directory(d)
    for src,dst,expected in FILES:
        data=pathlib.Path(src).read_bytes()
        need(blob(data)==expected,"staged blob mismatch")
        if dst.endswith(".py"): ast.parse(data.decode())
        else: json.loads(data)
        install(LANE/dst,data)
    a=json.loads((LANE/"authorization.json").read_text())
    need(a["provider_commit"]==PROVIDER and a["downstream_sync_commit"]==SYNC and a["explicit_compile_authorized"] is True and not a["publish"] and not a["finalize"],"wrong authorization")
    # Provisioning registration only. Never run the manager, serve, child,
    # or submit entry points from an Actions job.
    before=subprocess.run(["/usr/bin/crontab","-l"],capture_output=True,check=True,timeout=10).stdout
    lines=before.decode().splitlines()
    need("# BEGIN NETCUP GPT ENDPOINT WATCHDOG" in lines and "# END NETCUP GPT ENDPOINT WATCHDOG" in lines,"existing host cron manager not registered")
    block=[BEGIN,ENTRY,END]
    if BEGIN in lines or END in lines:
        i=lines.index(BEGIN)
        need(lines[i:i+3]==block and lines.count(BEGIN)==1 and lines.count(END)==1,"unexpected prior service registration")
        new=before
    else:
        new=before+(b"" if before.endswith(b"\n") else b"\n")+("\n".join(block)+"\n").encode()
        subprocess.run(["/usr/bin/crontab","-"],input=new,check=True,timeout=10)
    actual=subprocess.run(["/usr/bin/crontab","-l"],capture_output=True,check=True,timeout=10).stdout
    need(actual==new,"cron registration not exact")
    report={"schema":"netcup-host-managed-release-staging-v1","status":"HOST_MANAGED_AUTHORIZED_RELEASE_STAGED",
            "control_commit":os.environ["GITHUB_SHA"],"github_run_id":os.environ["GITHUB_RUN_ID"],
            "host":HOST,"provider_commit":PROVIDER,"downstream_sync_commit":SYNC,
            "request_id":a["request_id"],"worker_git_blob":a["worker_git_blob"],
            "authorization_git_blob":"46cdfc89aaed9f0546be262e2ec0fb21992e3345","source_inventory_digest":a["source_inventory_digest"],
            "host_manager_registration":ENTRY,"old_crontab_preserved":actual.startswith(before),
            "job_started_manager":False,"job_started_service":False,"request_submitted":False,
            "lean_execution":"NONE","lake_execution":"NONE","finalized":False,"published":False}
    out=pathlib.Path("ci-results/netcup-authorized-release-stage")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
if __name__=="__main__": main()
