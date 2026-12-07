#!/usr/bin/env python3
"""Netcup-only infrastructure test: no Lean, no Lake, no real work submission."""
import ast
import base64
import hashlib
import json
import os
import pathlib
import socket
import stat
import subprocess
import tempfile
import time
import types
from unittest.mock import patch

HOST="v2202607376101477840"
SOURCE=pathlib.Path("ops/bridge-brick/rootless-cached-work-v1.py")
SOURCE_BLOB="709939a871fe3fd825469d9b2525bda2caecb063"
PLAN=pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json")
PLAN_BLOB="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-work-v1")
OLD=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-v3/rootless-cached-mode-v3.py")
OLD_BLOB="c3755a28d3594683a3cf22c6c8d59fc136b8788f"
OLD_PID=3108477
ENV={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C"}

def need(ok,reason):
    if not ok: raise RuntimeError(reason)

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def client(inst,op):
    p=subprocess.run(["/usr/bin/python3","-I",str(inst),"client",op],
      capture_output=True,text=True,check=True,timeout=250,env=ENV)
    return json.loads(p.stdout)

def check_old():
    result={"expected_pid":OLD_PID,"post_job_liveness_verified":False}
    try:
        need(OLD.is_file() and not OLD.is_symlink() and blob(OLD.read_bytes())==OLD_BLOB,
             "v3 file mismatch")
        h=client(OLD,"health")
        pid=h.get("pid")
        need(h.get("service")=="NETCUP_ROOTLESS_CACHED_MODE_V3" and
             h.get("compiler_enabled") is False and h.get("status")=="OK",
             "v3 health mismatch")
        need(type(pid) is int and pid>1 and pathlib.Path("/proc",str(pid)).stat().st_uid==1001,
             "v3 process identity mismatch")
        argv=pathlib.Path("/proc",str(pid),"cmdline").read_bytes().split(b"\0")
        need(str(OLD).encode() in argv and b"serve" in argv,"v3 process argv mismatch")
        result.update(health=h,actual_pid=pid,post_job_liveness_verified=True,
                      same_pid_as_install=pid==OLD_PID)
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
        result.update(failure=type(e).__name__+": "+str(e)[:300])
    return result

def fixture_tests(tree):
    mod=types.ModuleType("synthetic_cached_work")
    mod.__dict__["__file__"]=str(SOURCE.resolve())
    exec(compile(tree,str(SOURCE),"exec"),mod.__dict__)
    req={"operation":"submit","request_id":mod.RID,"plan_git_blob":mod.PLAN_BLOB,
         "source_inventory_digest":mod.SOURCE_DIGEST}
    checks=[]
    def blocked(fn):
        try: fn()
        except (RuntimeError,ValueError): return True
        return False
    with tempfile.TemporaryDirectory(prefix="cached-work-fixture-") as d:
        root=pathlib.Path(d)
        output=root/"attempts"
        output.mkdir()
        with patch.object(mod,"STATE",root/"state.json"),patch.object(mod,"OUTPUT",output), \
             patch.object(mod,"AUTH",root/"authorization.json"), \
             patch.object(mod.subprocess,"Popen",side_effect=AssertionError("fixture may not launch process")), \
             patch.object(mod.threading.Thread,"start",side_effect=AssertionError("fixture may not launch thread")):
            need(blocked(mod.authorization),"disabled activation accepted")
            need(mod.handle(req)["status"]=="BLOCKED" and not mod.STATE.exists(),"disabled submit changed state")
            checks.append("disabled_compile_and_no_state_mutation")
            for invalid in ({**req,"command":"forbidden"},{**req,"request_id":"other"},
                            {**req,"source_inventory_digest":"0"*64},
                            {"operation":"finalize","request_id":mod.RID}):
                need(blocked(lambda:mod.handle(invalid)),"invalid request accepted")
            checks.append("scope_identity_and_operation_rejection")
            with patch.object(mod,"WORK_ENABLED",True):
                need(blocked(mod.authorization),"missing adopted provider pin accepted")
            checks.append("missing_provider_pin_rejected")
            plan={"source_mode":"FIXTURE_ONLY","source_commit":"0"*40,
                  "toolchain":"FIXTURE_ONLY","lean_executable_sha256":"0"*64,
                  "packages":[]}
            # Run the state machine with a pure Python fixture replacing the
            # entire sandbox. No executable, Lean, kernel or audit is called.
            calls=[]
            def synthetic(kind,module=None,job=None):
                calls.append((kind,module))
                if kind=="smoke": return {"status":"NETCUP_ROOTLESS_CACHED_MODE_SMOKE_PASS"}
                out=job/"out"
                out.mkdir(exist_ok=True)
                if module=="ConditionalSpine":
                    log=b"synthetic compiler error\n"
                    rc=1
                else:
                    log=b"synthetic output, not Lean\n"
                    rc=0
                    for ext in (".olean",".ilean"):
                        (out/(module+ext)).write_bytes(b"FIXTURE_ONLY")
                path=job/("compile-"+module+".log")
                path.write_bytes(log)
                return {"module":module,"returncode":rc,"elapsed_seconds":0,
                        "log_path":str(path),"log_bytes":len(log)}
            mod.atomic(mod.STATE,{"request_id":mod.RID,"status":"RUNNING"})
            with patch.object(mod,"authorization",return_value={"provider_commit":"FIXTURE_ONLY"}), \
                 patch.object(mod,"profile",return_value=plan), \
                 patch.object(mod,"snapshot",return_value=None), \
                 patch.object(mod,"verify_snapshot",return_value=None), \
                 patch.object(mod,"sandbox_attempt",side_effect=synthetic):
                mod.run_work()
                need(calls==[("smoke",None),("compile","Statements"),
                             ("compile","ConditionalSpine")],"incorrect failure ordering")
                s=mod.load_state()
                need(s["status"]=="FAILED" and s["classification"]=="NETCUP_WORK_FAILED",
                     "fixture failure not retained")
                checks.append("synthetic_failure_stops_remaining_modules")
                result=mod.handle({"operation":"result","request_id":mod.RID})
                need(result["source_mode"]=="FIXTURE_ONLY" and len(result["compiler_commands"])==2,
                     "fixture receipt mismatch")
                chunk=mod.handle({"operation":"diagnostics","request_id":mod.RID,"offset":0,"limit":8})
                need(len(base64.b64decode(chunk["base64"]))==8 and chunk["next_offset"]==8,
                     "fixture log page mismatch")
                checks.append("synthetic_failure_receipt_and_diagnostic_paging")
                with patch.object(mod,"WORK_ENABLED",True):
                    need(mod.handle(req)["status"]=="FAILED","terminal request retried")
                checks.append("duplicate_terminal_request_not_restarted")
                need(blocked(lambda:mod.handle({"operation":"diagnostics","request_id":mod.RID,
                                                 "offset":0,"limit":65537})),"oversized diagnostics accepted")
                p=output/s["job_directory"]/"combined.log"
                p.write_bytes(p.read_bytes()+b"tamper")
                need(blocked(lambda:mod.handle({"operation":"result","request_id":mod.RID})),
                     "corrupted diagnostics accepted")
                checks.append("tamper_and_range_rejection")
    return checks

def directory(p):
    p.mkdir(mode=0o700,exist_ok=True)
    st=p.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid==1001 and not st.st_mode&0o077,
         "unsafe directory "+str(p))

def write_exact(p,data):
    if not p.exists():
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    st=p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid==1001 and not st.st_mode&0o222 and p.read_bytes()==data,
         "installed bytes differ")

def main():
    need(socket.gethostname()==HOST and os.getuid()==1001 and os.getenv("GITHUB_ACTIONS")=="true","wrong host")
    data=SOURCE.read_bytes()
    need(blob(data)==SOURCE_BLOB,"worker Git blob mismatch")
    tree=ast.parse(data.decode())
    vals={}
    for n in tree.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            key=n.targets[0].id
            if key in ("WORK_ENABLED","APPROVED_PROVIDER_PIN"): vals[key]=ast.literal_eval(n.value)
    need(vals=={"WORK_ENABLED":False,"APPROVED_PROVIDER_PIN":None},"worker activation must remain disabled")
    plan=PLAN.read_bytes()
    need(blob(plan)==PLAN_BLOB and json.loads(plan)["enabled"] is False,"plan mismatch")
    old=check_old()
    checks=fixture_tests(tree)
    for d in (LANE.parent,LANE,LANE/"attempts"): directory(d)
    inst=LANE/SOURCE.name
    write_exact(inst,data)
    write_exact(LANE/"plan.json",plan)
    need(not (LANE/"authorization.json").exists(),"unexpected activation record")
    sock=LANE/"relay.sock"
    started=False
    if not sock.exists():
        with (LANE/"service.log").open("ab") as f:
            p=subprocess.Popen(["/usr/bin/python3","-I",str(inst),"serve"],
                  stdin=subprocess.DEVNULL,stdout=f,stderr=f,start_new_session=True,
                  close_fds=True,env={"PATH":"/usr/bin:/bin","HOME":"/home/ghrunner","LC_ALL":"C",
                                      "RUNNER_TRACKING_ID":""})
        started=True
        for _ in range(90):
            if sock.exists() or p.poll() is not None: break
            time.sleep(0.5)
    need(sock.is_socket(),"new socket missing")
    h=client(inst,"health")
    need(h.get("status")=="OK" and h.get("service")=="NETCUP_ROOTLESS_CACHED_WORK_V1" and
         h.get("compiler_enabled") is False and h.get("request_state",{}).get("status")=="IDLE",
         "incorrect service state")
    denied=client(inst,"submit")
    status=client(inst,"status")
    need(denied.get("status")=="BLOCKED" and status.get("status")=="IDLE" and
         not (LANE/"work-state.json").exists(),"disabled request mutated real state")
    smoke=client(inst,"smoke")
    report={"schema":"netcup-fixed-cached-work-inactive-validation-v1",
            "status":"ROOTLESS_CACHED_WORK_DISPATCH_INACTIVE_PASS" if smoke.get("status")=="NETCUP_ROOTLESS_CACHED_MODE_SMOKE_PASS" else "ROOTLESS_CACHED_WORK_DISPATCH_BLOCKED",
            "host":HOST,"control_commit":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],
            "source_git_blob":SOURCE_BLOB,"plan_git_blob":PLAN_BLOB,
            "v3_post_job_liveness":old,"synthetic_checks":checks,
            "installed_path":str(inst),"sidecar_started":started,"health":h,
            "disabled_submit":denied,"request_state_after_rejection":status,"smoke":smoke,
            "compiler_enabled":False,"real_work_request_submitted":False,
            "same_uid_outer_service":True,"provider_sync":False,
            "reboot_persistence_verified":False,"new_service_post_job_liveness_verified":False,
            "lean_execution":"NONE","lake_execution":"NONE","dependency_rebuilds":0,
            "evidence_promotion":"NONE"}
    out=pathlib.Path("ci-results/netcup-cached-work-inactive")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
    need(report["status"]=="ROOTLESS_CACHED_WORK_DISPATCH_INACTIVE_PASS","new sidecar smoke blocked")
if __name__=="__main__": main()
