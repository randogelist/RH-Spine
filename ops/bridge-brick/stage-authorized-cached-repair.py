#!/usr/bin/env python3
"""Provision fixed host-managed service registration; do not start or submit it."""
import ast, hashlib, json, os, pathlib, socket, stat, subprocess, re
HOST="v2202607376101477840"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v2")
PROVIDER="907982e75e97f285a5461cba0ed2511122698be6"
SYNC="9157e5ed0146b2fde57c61c5d6c4813791cef047"
FILES=[
 ("ops/bridge-brick/rootless-cached-work-authorized-v2.py","rootless-cached-work-authorized-v2.py","9bc93f875a617d3792afd5051ada9a2d19161833"),
 ("ops/bridge-brick/ensure-authorized-cached-work-service-v2.py","ensure-host-service.py","68ecf66075fa92e58b50d9d104913d0e906d60a6"),
 ("relay-candidates/FD-FC-PGRH/TEST000001/repairs/WORK-0002/authorization-v2.json","authorization.json","22b83b5627af445ce7391e4871f1247acea9f3cc"),
 ("relay-candidates/FD-FC-PGRH/TEST000001/repairs/WORK-0002/cached-work-plan.json","plan.json","81d923c6fd6eddb2965e2fd735328115c6479019")
]
BEGIN="# BEGIN NETCUP FIXED FD-FC-PGRH-WORK-0002 HOST SERVICE"
END="# END NETCUP FIXED FD-FC-PGRH-WORK-0002 HOST SERVICE"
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
def regular_bytes(p,limit=2*1024*1024):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_size<=limit,"not a bounded regular file")
        data=f.read(limit+1)
        need(len(data)<=limit,"file exceeds bound")
        return data

def prepare_source_and_verify_reuse(plan):
    reuse=plan["reuse"]
    parent=pathlib.Path(reuse["parent_lane"])
    state=json.loads(regular_bytes(parent/"work-state.json"))
    need(state.get("request_id")==reuse["parent_request_id"] and state.get("status")=="FAILED"
         and state.get("result_sha256")==reuse["parent_result_sha256"],"wrong parent state")
    name=state.get("job_directory")
    need(isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"bad parent work directory")
    job=parent/"attempts"/name
    need(job.is_dir() and not job.is_symlink(),"bad parent job")
    raw=regular_bytes(job/"result.json")
    need(hashlib.sha256(raw).hexdigest()==reuse["parent_result_sha256"],"parent receipt bytes mismatch")
    result=json.loads(raw)
    need(result["request_id"]==reuse["parent_request_id"] and result["status"]=="FAILED"
         and result["binary_inventory"]==reuse["binary_inventory"]
         and result["compiler_sha256"]==plan["lean_executable_sha256"]
         and result["dependency_package_revisions"]=={x["name"]:x["revision"] for x in plan["packages"]}
         and result["exact_source_file_hashes"]["Statements.lean"]==reuse["source_sha256"]
         and result["compiler_commands"][0]["module"]=="Statements"
         and result["compiler_commands"][0]["returncode"]==0
         and "-DwarningAsError=true" in result["compiler_commands"][0]["compiler_argv"],
         "parent reuse evidence mismatch")
    verified={}
    for name,info in reuse["binary_inventory"].items():
        data=regular_bytes(job/"out"/name)
        need(len(data)==info["bytes"] and hashlib.sha256(data).hexdigest()==info["sha256"],"parent binary hash mismatch")
        verified[name]=info
    src=pathlib.Path(plan["source_root"])
    old=pathlib.Path(reuse["parent_source_root"])
    need(src.parent==old.parent and src.name==plan["source_inventory_digest"],"unexpected source staging destination")
    directory(src)
    for name,h in plan["source_inventory_sha256"].items():
        need(pathlib.PurePath(name).name==name,"bad source member")
        if name=="ConditionalSpine.lean":
            data=regular_bytes(pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/repairs/WORK-0002/ConditionalSpine.lean"))
            need(blob(data)=="43736123d39a0a5af71a85e989a926ae216b6eb3","repair blob mismatch")
            before=regular_bytes(old/name)
            need(before.count(b"  letI : NeZero (factors i).modulus := (factors i).nonzero")==1
                 and before.replace(b"  letI : NeZero (factors i).modulus := (factors i).nonzero",
                                    b"  let : NeZero (factors i).modulus := (factors i).nonzero")==data,
                 "repair not exactly the linter-directed edit")
        else:
            data=regular_bytes(old/name)
        need(hashlib.sha256(data).hexdigest()==h,"source bytes mismatch: "+name)
        install(src/name,data)
    need(set(x.name for x in src.iterdir())==set(plan["source_inventory_sha256"]),"unexpected staged member")
    inv=json.dumps(plan["source_inventory_sha256"],sort_keys=True,separators=(",",":"))+"\n"
    need(hashlib.sha256(inv.encode()).hexdigest()==plan["source_inventory_digest"],"inventory digest mismatch")
    return verified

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
    plan=json.loads((LANE/"plan.json").read_text())
    verified=prepare_source_and_verify_reuse(plan)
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
            "authorization_git_blob":"22b83b5627af445ce7391e4871f1247acea9f3cc","source_inventory_digest":a["source_inventory_digest"],
            "host_manager_registration":ENTRY,"old_crontab_preserved":actual.startswith(before),
            "parent_binary_bytes_verified":verified,"rebuild_statements":False,
            "job_started_manager":False,"job_started_service":False,"request_submitted":False,
            "lean_execution":"NONE","lake_execution":"NONE","finalized":False,"published":False}
    out=pathlib.Path("ci-results/netcup-authorized-repair-stage")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
if __name__=="__main__": main()
