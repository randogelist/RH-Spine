#!/usr/bin/env python3
"""Cancel-only CI transition. No reruns, history deletion, or container changes."""
import json, os, time, urllib.request, urllib.error
from pathlib import Path
if os.environ["GITHUB_REPOSITORY"] != "randogelist/RH-Spine":
    raise SystemExit("Wrong repository")
api=os.environ["GITHUB_API_URL"]+"/repos/"+os.environ["GITHUB_REPOSITORY"]+"/actions/runs/"
token=os.environ["GH_TOKEN"]
self_id=int(os.environ["GITHUB_RUN_ID"])
plan=json.loads(Path("ops/actions-cancel-plan-20261123.json").read_text())["runs"]
out=Path("restart-results")
out.mkdir(exist_ok=True)
report=[]
def call(method,path):
    req=urllib.request.Request(api+path,method=method,
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                 "X-GitHub-Api-Version":"2022-11-28","User-Agent":"rh-spine-cancel-only"},
        data=b"" if method=="POST" else None)
    try:
        with urllib.request.urlopen(req,timeout=20) as r:
            raw=r.read()
            return r.status,json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code,{"error":e.read().decode(errors="replace")[:500]}
    except Exception as e:
        return 0,{"error":str(e)[:500]}
def save():
    (out/"cancel-report.json").write_text(json.dumps(report,indent=2)+"\n")
for row in plan:
    item=dict(row)
    report.append(item)
    if row["id"]==self_id:
        item["result"]="controller excluded"
    else:
        status,data=call("GET",str(row["id"]))
        if status!=200:
            item["result"]="inspection failed"
            item["http"]=status
        elif data.get("head_branch")!=row["branch"] or data.get("head_sha")!=row["sha"]:
            item["result"]="identity mismatch"
        elif data.get("status")=="completed":
            item["result"]="already completed: "+str(data.get("conclusion"))
        else:
            status,data=call("POST",str(row["id"])+"/cancel")
            item["http"]=status
            item["result"]="cancellation requested" if status==202 else "cancellation request failed"
    print("CANCEL_ONLY",json.dumps(item),flush=True)
    save()
deadline=time.monotonic()+120
pending=[x for x in report if x["result"]=="cancellation requested"]
while pending and time.monotonic()<deadline:
    remain=[]
    for item in pending:
        status,data=call("GET",str(item["id"]))
        if status==200 and data.get("status")=="completed":
            item["result"]="completed: "+str(data.get("conclusion"))
        else:
            remain.append(item)
    pending=remain
    save()
    if pending: time.sleep(8)
for item in pending:
    item["result"]="cancellation requested; not yet confirmed"
save()
with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
    f.write("## Cancel-only CI transition\n\nNo reruns; successful receipts and persistent states preserved.\n\n")
    for item in report:
        f.write(f"- {item['id']}: {item['result']}\n")
print("CANCEL_ONLY_REPORT "+json.dumps(report),flush=True)
if any(not x["result"].startswith(("completed:","already completed:","controller excluded")) for x in report):
    raise SystemExit(1)
