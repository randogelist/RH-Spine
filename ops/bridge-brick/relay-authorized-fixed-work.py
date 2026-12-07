#!/usr/bin/env python3
"""Exact authorized relay only. No service launch, compiler invocation or shell."""
import base64, hashlib, json, os, pathlib, re, socket, stat, struct, time
HOST="v2202607376101477840"
RID="FD-FC-PGRH-WORK-0001"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v1")
WORKER=LANE/"rootless-cached-work-authorized-v1.py"
WB="466a481f1dd07785bdaf7fef422c077f5750fe7a"
AB="46cdfc89aaed9f0546be262e2ec0fb21992e3345"
PB="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
SD="f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc"
PIN="907982e75e97f285a5461cba0ed2511122698be6"
SYNC="9157e5ed0146b2fde57c61c5d6c4813791cef047"
DISPATCH=pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/dispatch-authorized-work-0001.json")
MODULES=["Statements","ConditionalSpine","Audit"]
MAX_LOG=32*1024*1024
MAX=1024*1024
OUT=pathlib.Path("ci-results/netcup-fixed-authorized-work")
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def read(p,limit):
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size<=limit,"bad file type/size")
        data=f.read(limit+1)
        need(len(data)<=limit,"oversize file")
        return data
def blob(p):
    b=read(p,2*MAX)
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size<=64*MAX,"bad binary member")
        for b in iter(lambda:f.read(MAX),b""): h.update(b)
    return {"sha256":h.hexdigest(),"bytes":s.st_size}
def write(name,value):
    (OUT/name).write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
def request(op,pid=None,**kw):
    payload={"operation":op,**kw}
    if op!="health": payload["request_id"]=RID
    if op=="submit": payload.update(plan_git_blob=PB,source_inventory_digest=SD)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(15)
        s.connect(str(LANE/"relay.sock"))
        peer,uid,gid=struct.unpack("3i",s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        need(uid==1001 and (pid is None or pid==peer),"wrong server credentials")
        s.sendall((json.dumps(payload)+"\n").encode())
        with s.makefile("rb") as f: raw=f.readline(MAX+1)
    need(len(raw)<=MAX and raw.endswith(b"\n"),"bad response frame")
    result=json.loads(raw)
    if op=="health": need(result.get("pid")==peer,"socket peer PID mismatch")
    return result
def launch():
    deadline=time.monotonic()+100
    while True:
        try:
            receipt=json.loads(read(LANE/"launch-receipt.json",MAX))
            h=request("health",receipt.get("service_pid"))
            break
        except (FileNotFoundError,ConnectionRefusedError,TimeoutError):
            if time.monotonic()>=deadline: raise RuntimeError("independent host launch not available")
            time.sleep(2)
    need(receipt.get("schema")=="netcup-host-manager-launch-v1" and receipt.get("host")==HOST
         and receipt.get("worker_git_blob")==WB and receipt.get("authorization_git_blob")==AB
         and receipt.get("provider_commit")==PIN and receipt.get("downstream_sync_commit")==SYNC
         and receipt.get("github_job_launcher") is False and receipt.get("request_submitted") is False
         and any(x["comm"].lower() in ("cron","crond") for x in receipt.get("manager_ancestry",[])),
         "host management receipt mismatch")
    need(h.get("status")=="OK" and h.get("service")=="NETCUP_ROOTLESS_CACHED_WORK_AUTHORIZED_V1"
         and h.get("worker_git_blob")==WB and h.get("provider_commit")==PIN
         and h.get("downstream_sync_commit")==SYNC and h.get("compiler_enabled") is True
         and h.get("plan_git_blob")==PB and h.get("source_inventory_digest")==SD
         and any(x["comm"].lower() in ("cron","crond") for x in h.get("host_manager_ancestry",[])),
         "active service identity mismatch")
    pid=h["pid"]
    need(type(pid) is int and pid>1 and pathlib.Path("/proc",str(pid)).stat().st_uid==1001,"service pid mismatch")
    argv=pathlib.Path("/proc",str(pid),"cmdline").read_bytes().split(b"\0")
    need(str(WORKER).encode() in argv and b"serve" in argv,"service command mismatch")
    write("launch-receipt.json",receipt)
    write("health.json",h)
    print("NETCUP_INDEPENDENT_HOST_SERVICE_VERIFIED pid="+str(pid),flush=True)
    return pid,h
def receive(pid,state,plan):
    r=request("result",pid)
    need(r.get("schema")=="netcup-cached-module-work-result-v1" and r.get("request_id")==RID
         and r.get("hostname")==HOST and r.get("worker_git_blob")==WB and r.get("plan_git_blob")==PB
         and r.get("source_inventory_digest")==SD and r.get("status")==state["status"]
         and r.get("finalized") is False and r.get("published") is False,"result identity mismatch")
    need(hashlib.sha256((json.dumps(r,sort_keys=True,indent=2)+"\n").encode()).hexdigest()==state.get("result_sha256"),"state/result digest mismatch")
    log=bytearray()
    expected=r["combined_log_sha256"]
    while True:
        q=request("diagnostics",pid,offset=len(log),limit=65536)
        need(q.get("request_id")==RID and q.get("offset")==len(log) and q.get("combined_log_sha256")==expected,"diagnostic identity mismatch")
        part=base64.b64decode(q["base64"],validate=True)
        log.extend(part)
        need(len(log)<=MAX_LOG and q["next_offset"]==len(log),"bad diagnostic range")
        if len(log)==q["total_bytes"]: break
        need(part and len(log)<q["total_bytes"],"incomplete diagnostic stream")
    need(hashlib.sha256(log).hexdigest()==expected,"diagnostic hash mismatch")
    write("result.json",r)
    (OUT/"combined.log").write_bytes(log)
    text=log.decode(errors="replace")
    print("NETCUP_RESULT_JSON "+json.dumps(r,sort_keys=True),flush=True)
    print("NETCUP_DIAGNOSTIC_BEGIN\n"+text[-22000:]+"\nNETCUP_DIAGNOSTIC_END",flush=True)
    checkpoint=False
    audit=[]
    inventory_ok=False
    if r["status"]=="PASS":
        need(r["classification"]=="NETCUP_WORK_PASS" and r.get("provider_commit")==PIN
             and r.get("downstream_sync_commit")==SYNC and r.get("source_commit")==plan["source_commit"]
             and r.get("source_mode")==plan["source_mode"] and r.get("toolchain")==plan["toolchain"]
             and r.get("compiler_sha256")==plan["lean_executable_sha256"]
             and r.get("exact_source_file_hashes")==plan["source_inventory_sha256"]
             and r.get("dependency_package_revisions")=={x["name"]:x["revision"] for x in plan["packages"]},
             "work provenance mismatch")
        need([x["module"] for x in r["compiler_commands"]]==MODULES and all(x["returncode"]==0 for x in r["compiler_commands"]),
             "module exit evidence mismatch")
        raw=json.loads(read(LANE/"work-state.json",MAX))
        name=raw.get("job_directory")
        need(raw["status"]=="PASS" and raw["result_sha256"]==state["result_sha256"] and isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"local terminal state mismatch")
        out=LANE/"attempts"/name/"out"
        need(out.is_dir() and not out.is_symlink() and not out.parent.is_symlink(),"output directory mismatch")
        inv={f.name:sha(f) for f in sorted(out.iterdir())}
        need(inv==r["binary_inventory"] and all(m+ext in inv and inv[m+ext]["bytes"]>0 for m in MODULES for ext in (".olean",".ilean")),"binary inventory hash mismatch")
        inventory_ok=True
        names=["FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH","FINITE_DIRICHLET_FACTORIZATION_GRH_IMP_FRONTIER_PUBLISHED","FINITE_DIRICHLET_FACTORIZATION_GRH_IFF_FRONTIER_PUBLISHED","conditionalSpine"]
        for name in names:
            # Lean prints theorem-specific axiom lists; preserve actual report.
            pat=re.compile(r"^.*(?:\.|')"+re.escape(name)+r"'[^\n]*(?:depends on axioms|does not depend on any axioms)[^\n]*(?:\n[^\n]*\])?",re.MULTILINE)
            m=pat.search(text)
            if not m:
                # A multiline qualified name or prefix is handled by the
                # actual audit review; never infer a missing report.
                continue
            audit.append({"theorem":name,"report":m.group(0)})
        checkpoint=len(audit)==4
    summary={"schema":"netcup-fixed-work-relay-receipt-v1","status":"NETCUP_RESULT_RETRIEVED",
             "host":HOST,"request_id":RID,"control_commit":os.environ["GITHUB_SHA"],
             "github_run_id":os.environ["GITHUB_RUN_ID"],"provider_commit":PIN,"downstream_sync_commit":SYNC,
             "worker_git_blob":WB,"plan_git_blob":PB,"source_inventory_digest":SD,
             "result_sha256":state["result_sha256"],"combined_log_sha256":expected,
             "work_status":r["status"],"work_classification":r["classification"],
             "binary_bytes_verified":inventory_ok,"axiom_reports_found":audit,
             "spine_compiled_checkpoint":checkpoint,"theorem_axiom_surface_requires_review":True,
             "job_started_service":False,"job_invoked_lean_lake":False,
             "finalized":False,"published":False}
    write("relay-receipt.json",summary)
    print("NETCUP_RELAY_RECEIPT "+json.dumps(summary,sort_keys=True),flush=True)
    return r["status"]=="PASS" and checkpoint
def main():
    need(socket.gethostname()==HOST and os.getuid()==1001 and os.getenv("GITHUB_ACTIONS")=="true","wrong relay host")
    OUT.mkdir(parents=True,exist_ok=False)
    d=json.loads(DISPATCH.read_text())
    need(d=={"schema":"netcup-explicit-fixed-work-dispatch-v1","operation":"CACHED_MODULE_WORK_PASS","request_id":"FD-FC-PGRH-WORK-0001","provider_commit":"907982e75e97f285a5461cba0ed2511122698be6","downstream_sync_commit":"9157e5ed0146b2fde57c61c5d6c4813791cef047","worker_git_blob":"466a481f1dd07785bdaf7fef422c077f5750fe7a","authorization_git_blob":"46cdfc89aaed9f0546be262e2ec0fb21992e3345","plan_git_blob":"7e5fc928fee50d2079a7eefa7b3065f8c1f5377e","source_inventory_digest":"f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc","host":"v2202607376101477840","staging_control_commit":"f418162857d50a2be6d47cb8c2329b1859758736","staging_run_id":45539727819,"explicit_user_authorization":"Adopt provider v1.1.0. Sync Workflow. Compile FD-FC-PGRH-WORK-0001 on Netcup.","allow_service_launch":False,"allow_dependency_update":False,"allow_finalization":False,"allow_publication":False},"explicit dispatch mismatch")
    need(blob(WORKER)==WB and blob(LANE/"authorization.json")==AB and blob(LANE/"plan.json")==PB,"installed release mismatch")
    plan=json.loads(read(LANE/"plan.json",MAX))
    pid,h=launch()
    state=h["request_state"]
    if state["status"]=="IDLE":
        state=request("submit",pid)
        need(state.get("request_id")==RID and state.get("status") in ("RUNNING","PASS","FAILED"),"request rejected: "+str(state))
    else:
        need(state["status"] in ("RUNNING","PASS","FAILED"),"existing request not retriable")
    write("submitted-state.json",state)
    print("NETCUP_EXPLICIT_WORK_SUBMITTED "+json.dumps(state,sort_keys=True),flush=True)
    deadline=time.monotonic()+300
    while state["status"]=="RUNNING":
        if time.monotonic()>=deadline:
            write("pending-state.json",state)
            print("NETCUP_WORK_PENDING",flush=True)
            return
        time.sleep(3)
        state=request("status",pid)
    need(state["status"] in ("PASS","FAILED"),"work interrupted or blocked: "+str(state))
    ok=receive(pid,state,plan)
    need(ok,"checkpoint not reached; see exact compiler result and audit log")
if __name__=="__main__": main()
