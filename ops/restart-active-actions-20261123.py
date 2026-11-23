#!/usr/bin/env python3
"""Restart the snapshot of unfinished RH-Spine Actions; never delete evidence."""
import json, os, time, urllib.request, urllib.error
from pathlib import Path

repo = os.environ["GITHUB_REPOSITORY"]
if repo != "randogelist/RH-Spine":
    raise SystemExit("Wrong repository")
token = os.environ["GH_TOKEN"]
api = os.environ.get("GITHUB_API_URL","https://api.github.com")+"/repos/"+repo+"/actions/runs/"
plan = json.loads(Path("ops/actions-restart-plan-20261123.json").read_text())["runs"]
out = Path("restart-results")
out.mkdir(exist_ok=True)
report = []
def save():
    (out/"restart-report.json").write_text(json.dumps(report,indent=2)+"\n")
def request(method, path):
    req=urllib.request.Request(api+path,method=method,
        headers={"Authorization":"Bearer "+token,
                 "Accept":"application/vnd.github+json",
                 "X-GitHub-Api-Version":"2022-11-28",
                 "User-Agent":"rh-spine-actions-restart"},
        data=b"" if method=="POST" else None)
    try:
        with urllib.request.urlopen(req,timeout=25) as r:
            raw=r.read().decode()
            return r.status,json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code,{"error":e.read().decode(errors="replace")[:500]}
    except Exception as e:
        return 0,{"error":str(e)[:500]}
def inspect(row):
    status,data=request("GET",str(row["id"]))
    if status!=200: return None,"GET "+str(status)+" "+str(data)
    if data.get("head_sha")!=row["sha"] or data.get("head_branch")!=row["branch"]:
        return None,"source identity mismatch"
    if data.get("run_attempt")!=row["attempt"]:
        return None,"attempt already advanced"
    return data,None

# Phase 1: cancel all runs that were unfinished when the user requested reset.
# The controller itself and any newly submitted work are excluded by exact ID.
for row in plan:
    result=dict(row)
    report.append(result)
    data,error=inspect(row)
    if error:
        result["cancel"]=error
    elif data["status"]=="completed":
        result["cancel"]="already completed: "+str(data.get("conclusion"))
    else:
        status,body=request("POST",str(row["id"])+"/cancel")
        result["cancel_http"]=status
        result["cancel"]="requested" if status==202 else str(body)
    print("CANCEL",result["id"],result["cancel"],flush=True)
    save()

# Phase 2: wait for cancellation. Never force-cancel or touch host/container state.
deadline=time.monotonic()+300
pending=[r for r in report if r["restart"]]
while pending and time.monotonic()<deadline:
    remaining=[]
    for result in pending:
        data,error=inspect(result)
        if error:
            result["restart_result"]=error
        elif data["status"]!="completed":
            remaining.append(result)
            continue
        elif data.get("conclusion")=="success":
            result["restart_result"]="preserved successful receipt; no replay"
        else:
            # Rerun ALL jobs of the exact original workflow attempt, not just failed jobs.
            status,body=request("POST",str(result["id"])+"/rerun")
            result["rerun_http"]=status
            result["restart_result"]="requested full rerun" if status in (201,202) else str(body)
        print("RESTART",result["id"],result["restart_result"],flush=True)
        save()
    pending=remaining
    if pending: time.sleep(10)
for result in pending:
    result["restart_result"]="blocked: run not yet completed; no forced termination"
for result in report:
    if not result["restart"]:
        result["restart_result"]="not replayed: "+result["reason"]
save()
summary=Path(os.environ["GITHUB_STEP_SUMMARY"])
with summary.open("a") as f:
    f.write("## Repository-wide active Actions restart\n\n")
    f.write("| Run | Cancellation | Restart |\n|---|---|---|\n")
    for r in report:
        f.write(f"| {r['id']} | {r.get('cancel','unknown')} | {r.get('restart_result','unknown')} |\n")
print("RESTART_REPORT "+json.dumps(report),flush=True)
if any(r.get("restart") and r.get("rerun_http") not in (201,202)
       and not str(r.get("restart_result","")).startswith(("preserved successful","attempt already advanced"))
       for r in report):
    raise SystemExit(1)
