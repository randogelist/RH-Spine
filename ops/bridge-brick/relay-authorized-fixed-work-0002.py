#!/usr/bin/env python3
"""Exact authorized relay only. No service launch, compiler invocation or shell."""
import base64, hashlib, json, os, pathlib, re, socket, stat, struct, time
HOST="v2202607376101477840"
RID="FD-FC-PGRH-WORK-0002"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v2")
WORKER=LANE/"rootless-cached-work-authorized-v2.py"
WB="9bc93f875a617d3792afd5051ada9a2d19161833"
AB="22b83b5627af445ce7391e4871f1247acea9f3cc"
PB="81d923c6fd6eddb2965e2fd735328115c6479019"
SD="a657ce84eb35a10ca738e96c29f44e540fa18a667f939360219fb0b138864c24"
PIN="907982e75e97f285a5461cba0ed2511122698be6"
SYNC="9157e5ed0146b2fde57c61c5d6c4813791cef047"
DISPATCH=pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/repairs/WORK-0002/dispatch-authorized-work-0002.json")
MODULES=["Statements","ConditionalSpine","Audit"]
COMPILE_MODULES=["ConditionalSpine","Audit"]
MAX_LOG=32*1024*1024
MAX=1024*1024
OUT=pathlib.Path("ci-results/netcup-fixed-authorized-work-0002")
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
    need(h.get("status")=="OK" and h.get("service")=="NETCUP_ROOTLESS_CACHED_WORK_AUTHORIZED_V2"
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
    reuse_ok=False
    standard_axioms_only=False
    if r["status"]=="PASS":
        need(r["classification"]=="NETCUP_WORK_PASS" and r.get("provider_commit")==PIN
             and r.get("downstream_sync_commit")==SYNC and r.get("source_commit")==plan["source_commit"]
             and r.get("source_mode")==plan["source_mode"] and r.get("toolchain")==plan["toolchain"]
             and r.get("compiler_sha256")==plan["lean_executable_sha256"]
             and r.get("exact_source_file_hashes")==plan["source_inventory_sha256"]
             and r.get("dependency_package_revisions")=={x["name"]:x["revision"] for x in plan["packages"]},
             "work provenance mismatch")
        need([x["module"] for x in r["compiler_commands"]]==COMPILE_MODULES and
             all(x["returncode"]==0 and "-DwarningAsError=true" in x["compiler_argv"] for x in r["compiler_commands"]),
             "strict repair module exit evidence mismatch")
        expected_reuse={"module":"Statements","mode":"HASH_VERIFIED_REUSE",
             "parent_request_id":plan["reuse"]["parent_request_id"],
             "parent_result_sha256":plan["reuse"]["parent_result_sha256"],
             "source_sha256":plan["reuse"]["source_sha256"],
             "binary_inventory":plan["reuse"]["binary_inventory"],
             "actual_binary_bytes_verified":True,"recompiled":False}
        need(r.get("reused_modules")==[expected_reuse],"mandatory reuse receipt mismatch")
        raw=json.loads(read(LANE/"work-state.json",MAX))
        name=raw.get("job_directory")
        need(raw["status"]=="PASS" and raw["result_sha256"]==state["result_sha256"] and isinstance(name,str) and re.fullmatch(r"work-[a-z0-9_]+",name),"local terminal state mismatch")
        out=LANE/"attempts"/name/"out"
        need(out.is_dir() and not out.is_symlink() and not out.parent.is_symlink(),"output directory mismatch")
        inv={f.name:sha(f) for f in sorted(out.iterdir())}
        need(inv==r["binary_inventory"] and all(m+ext in inv and inv[m+ext]["bytes"]>0 for m in MODULES for ext in (".olean",".ilean")),"binary inventory hash mismatch")
        inventory_ok=True
        need(all(inv.get(k)==v for k,v in plan["reuse"]["binary_inventory"].items()),"retained Statements hash mismatch")
        reuse_ok=True
        names=["FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH","FINITE_DIRICHLET_FACTORIZATION_GRH_IMP_FRONTIER_PUBLISHED","FINITE_DIRICHLET_FACTORIZATION_GRH_IFF_FRONTIER_PUBLISHED","conditionalSpine"]
        allowed={"propext","Classical.choice","Quot.sound"}
        for name in names:
            pattern=re.compile(r"(?m)^'(?:(?:FiniteDirichletFactorizationClosure)\.)?"+re.escape(name)+r"'\s+(?:depends on axioms:\s*(\[[^\]]*\])|does not depend on any axioms)")
            matches=list(pattern.finditer(text))
            if len(matches)!=1: continue
            m=matches[0]
            axioms=[] if m.group(1) is None else [x.strip() for x in m.group(1)[1:-1].split(",") if x.strip()]
            audit.append({"theorem":name,"report":m.group(0),"axioms":axioms,"standard_only":set(axioms)<=allowed})
        standard_axioms_only=len(audit)==4 and all(x["standard_only"] for x in audit)
        checkpoint=inventory_ok and reuse_ok and standard_axioms_only
    summary={"schema":"netcup-fixed-work-relay-receipt-v1","status":"NETCUP_RESULT_RETRIEVED",
             "host":HOST,"request_id":RID,"control_commit":os.environ["GITHUB_SHA"],
             "github_run_id":os.environ["GITHUB_RUN_ID"],"provider_commit":PIN,"downstream_sync_commit":SYNC,
             "worker_git_blob":WB,"plan_git_blob":PB,"source_inventory_digest":SD,
             "result_sha256":state["result_sha256"],"combined_log_sha256":expected,
             "work_status":r["status"],"work_classification":r["classification"],
             "binary_bytes_verified":inventory_ok,"statements_reuse_verified":reuse_ok,
             "strict_warning_checks":True,"axiom_reports_found":audit,"standard_axioms_only":standard_axioms_only,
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
    need(d=={"schema":"netcup-explicit-fixed-work-dispatch-v1","operation":"CACHED_MODULE_WORK_PASS","request_id":"FD-FC-PGRH-WORK-0002","provider_commit":"907982e75e97f285a5461cba0ed2511122698be6","downstream_sync_commit":"9157e5ed0146b2fde57c61c5d6c4813791cef047","worker_git_blob":"9bc93f875a617d3792afd5051ada9a2d19161833","authorization_git_blob":"22b83b5627af445ce7391e4871f1247acea9f3cc","plan_git_blob":"81d923c6fd6eddb2965e2fd735328115c6479019","source_inventory_digest":"a657ce84eb35a10ca738e96c29f44e540fa18a667f939360219fb0b138864c24","host":"v2202607376101477840","staging_control_commit":"47e14422b10ef8bff12aeb98ab6a5b596978bd35","staging_run_id":45540367486,"explicit_user_authorization":"Compile FD-FC-PGRH-WORK-0002 on Netcup. Reuse the hash-verified Statements binary and retain strict warning checks.","allow_service_launch":False,"allow_dependency_update":False,"allow_finalization":False,"allow_publication":False,"require_statements_binary_reuse":True,"warning_as_error":True},"explicit dispatch mismatch")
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
