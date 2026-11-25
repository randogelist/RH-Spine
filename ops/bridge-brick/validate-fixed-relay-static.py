#!/usr/bin/env python3
"""Static syntax, synthetic broker state tests, and read-only deployment inventory.
No installer, worker, socket submission, Lean, Lake, Docker, or privilege use.
"""
import ast
import base64
import hashlib
import json
import os
import pathlib
import pwd
import socket
import stat
import subprocess
import tempfile
import types
from unittest.mock import patch

HOST="v2202607376101477840"
BASE=pathlib.Path("ops/bridge-brick")
PLAN=pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001/cached-work-plan.json")
PROFILE=pathlib.Path("/srv/netcup-spine-worker/TEST000001")
CONFIG=pathlib.Path("/etc/netcup-spine-worker/TEST000001.json")
SOCK=pathlib.Path("/run/netcup-test000001-relay.sock")
UNIT="netcup-test000001-relay.socket"

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def read(path):
    return path.read_text(encoding="utf-8")

def gitblob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def test_source():
    paths={
        "PLAN_BYTES":PLAN,
        "WORKER_BYTES":BASE/"cached-test000001-worker-admin-mapped.py",
        "RELAY_BROKER":BASE/"test000001-relay.py",
        "RELAY_CLIENT":BASE/"test000001-relay-client.py",
        "RELAY_SERVICE":BASE/"systemd/netcup-test000001-relay.service",
        "RELAY_SOCKET":BASE/"systemd/netcup-test000001-relay.socket",
    }
    boot=BASE/"provision-test000001-admin-v2.py"
    tree=ast.parse(read(boot),filename=str(boot))
    embedded={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            key=node.targets[0].id
            if key in paths: embedded[key]=ast.literal_eval(node.value)
    require(set(embedded)==set(paths),"missing embedded component")
    require(all(embedded[k].encode()==p.read_bytes() for k,p in paths.items()),"embedded component mismatch")
    checked=[]
    for p in [boot,*[p for p in paths.values() if p.suffix==".py"]]:
        ast.parse(read(p),filename=str(p))
        checked.append(str(p))
    require(gitblob(PLAN.read_bytes())=="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e","plan changed")
    require(json.loads(read(PLAN))["enabled"] is False,"plan enabled unexpectedly")
    return checked, sorted(embedded)

def synthetic_tests():
    # Import only the broker definitions from this exact reviewed checkout.
    # The module's __main__ guard is never invoked; external execution paths
    # are replaced by mocks that cannot launch subprocesses or threads.
    broker=types.ModuleType("synthetic_broker")
    p=BASE/"test000001-relay.py"
    exec(compile(ast.parse(read(p),filename=str(p)),str(p),"exec"),broker.__dict__)
    checks=[]
    disabled={"enabled":False}
    enabled={"enabled":True,"adopted_provider_commit":"a"*40,
             "downstream_provider_commit":"a"*40,"provider_sync_reviewed":True,
             "isolation_reviewed":True,"work_request_authorized":True}
    request={"operation":"submit","request_id":broker.RID,
             "plan_git_blob":broker.PLAN,"source_inventory_digest":broker.SOURCE}
    def rejected(payload):
        try: broker.handle(payload)
        except ValueError: return True
        return False
    with tempfile.TemporaryDirectory(prefix="netcup-relay-fixture-") as tmp:
        root=pathlib.Path(tmp)
        with patch.object(broker,"ROOT",root),patch.object(broker,"STATE",root/"state.json"), \
             patch.object(broker,"config",return_value=disabled) as cfg, \
             patch.object(broker.subprocess,"run",side_effect=AssertionError("subprocess forbidden in fixture")), \
             patch.object(broker.threading.Thread,"start",side_effect=AssertionError("thread forbidden in fixture")):
            require(broker.handle({"operation":"health"})["activation_enabled"] is False,"disabled health")
            checks.append("disabled_health")
            require(broker.handle(request)["status"]=="BLOCKED" and not broker.STATE.exists(),"disabled submit")
            checks.append("disabled_submit_no_state")
            require(rejected({**request,"command":"forbidden"}),"extra field accepted")
            require(rejected({**request,"request_id":"not-approved"}),"wrong ID accepted")
            require(rejected({**request,"plan_git_blob":"0"*40}),"wrong plan accepted")
            require(rejected({"operation":"finalize","request_id":broker.RID}),"finalization accepted")
            checks.append("reject_extra_fields_wrong_id_wrong_plan_finalize")
            require(not broker.authorized({**enabled,"adopted_provider_commit":broker.OLD_PIN,
                                             "downstream_provider_commit":broker.OLD_PIN}),"old pin accepted")
            require(not broker.authorized({**enabled,"isolation_reviewed":False}),"isolation bypass")
            checks.append("activation_pin_and_isolation_gate")
            cfg.return_value=enabled
            broker.atomic(broker.STATE,{"status":"RUNNING","request_id":broker.RID})
            require(broker.handle(request)["status"]=="RUNNING","duplicate running request")
            checks.append("duplicate_no_thread")
            log=b"synthetic diagnostics only\n"
            job=root/"work-fixture"
            job.mkdir()
            receipt={"request_id":broker.RID,"plan_git_blob":broker.PLAN,
                 "source_inventory_digest":broker.SOURCE,"hostname":broker.HOST,
                 "finalized":False,"published":False,"status":"FAILED",
                 "classification":"NETCUP_WORK_FAILED",
                 "combined_log_sha256":hashlib.sha256(log).hexdigest()}
            raw=(json.dumps(receipt,sort_keys=True)+"\n").encode()
            (job/"result.json").write_bytes(raw)
            (job/"combined.log").write_bytes(log)
            broker.atomic(broker.STATE,{"status":"FAILED","request_id":broker.RID,
                 "job_directory":job.name,"result_sha256":hashlib.sha256(raw).hexdigest()})
            require(broker.handle({"operation":"result","request_id":broker.RID})==receipt,"result mismatch")
            d=broker.handle({"operation":"diagnostics","request_id":broker.RID,"offset":0,"limit":7})
            require(base64.b64decode(d["base64"])==log[:7] and d["next_offset"]==7,"diagnostic range mismatch")
            checks.append("synthetic_failed_receipt_and_paged_log")
            require(rejected({"operation":"diagnostics","request_id":broker.RID,"offset":0,"limit":65537}),"oversize log request")
            (job/"combined.log").write_bytes(log+b"changed")
            require(rejected({"operation":"result","request_id":broker.RID}),"tampered log accepted")
            checks.append("reject_oversize_and_tampered_log")
            require(broker.handle(request)["status"]=="FAILED","terminal request reran")
            checks.append("terminal_request_not_restarted")
    return checks

def metadata(path):
    try:
        s=path.lstat()
        return {"present":True,"uid":s.st_uid,"gid":s.st_gid,
                "mode":oct(stat.S_IMODE(s.st_mode)),"socket":stat.S_ISSOCK(s.st_mode),
                "symlink":stat.S_ISLNK(s.st_mode)}
    except OSError:
        return {"present":False}

def mount_ready(path):
    try:
        return path.is_dir() and bool(os.statvfs(path).f_flag & os.ST_RDONLY)
    except OSError:
        return False

def unit_state(op):
    p=subprocess.run(["/usr/bin/systemctl",op,UNIT],capture_output=True,text=True,timeout=10)
    return {"returncode":p.returncode,"value":p.stdout.strip()[:128]}

def inspect():
    try:
        user=pwd.getpwnam("netcup-spine-worker")
        worker={"present":True,"uid":user.pw_uid}
    except KeyError: worker={"present":False}
    plan=json.loads(read(PLAN))
    mount_names=["toolchain"]+["deps/"+p["name"] for p in plan["packages"] if p["minimum_olean_count"]]
    mounts={n:mount_ready(PROFILE/n) for n in mount_names}
    return {"worker_account":worker,"bubblewrap":metadata(pathlib.Path("/usr/bin/bwrap")),
       "activation_metadata":metadata(CONFIG),"socket_metadata":metadata(SOCK),
       "socket_is_active":unit_state("is-active"),"socket_is_enabled":unit_state("is-enabled"),
       "read_only_mount_flags":mounts,"all_nine_mount_flags_read_only":all(mounts.values()),
       "live_worker_smoke_verified":False,"live_socket_request_sent":False,
       "deployment_status":"PRESENT_NEEDS_REVIEW" if worker["present"] and SOCK.is_socket() and all(mounts.values()) else "NOT_READY"}

def main():
    require(socket.gethostname()==HOST and os.environ.get("GITHUB_ACTIONS")=="true","wrong host")
    checked,embedded=test_source()
    tests=synthetic_tests()
    report={"schema":"netcup-relay-static-validation-v1","status":"STATIC_VALIDATION_PASS",
      "host":HOST,"run_id":os.environ["GITHUB_RUN_ID"],"control_commit":os.environ["GITHUB_SHA"],
      "python_ast_parsed":checked,"embedded_bytes_match":embedded,"synthetic_checks":tests,
      "live_deployment_inventory":inspect(),"classification_ceiling":"INFRASTRUCTURE_ONLY",
      "installer_executed":False,"compiler_request_submitted":False,"lean_execution":"NONE",
      "lake_execution":"NONE","docker_execution":"NONE","proof_evidence_promotion":"NONE"}
    out=pathlib.Path("ci-results/netcup-relay-static")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))
    print("NETCUP_RELAY_STATIC_VALIDATION_PASS")
if __name__=="__main__": main()
