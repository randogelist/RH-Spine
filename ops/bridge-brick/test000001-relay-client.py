#!/usr/bin/env python3
"""Fixed local relay client. No compiler, shell, SSH, or privilege invocation."""
import argparse
import base64
import hashlib
import json
import pathlib
import socket
import sys

SOCKET="/run/netcup-test000001-relay.sock"
RID="FD-FC-PGRH-WORK-0001"
PLAN="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
SOURCE="f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc"

def call(op,**extra):
    req={"operation":op,**extra}
    if op not in ("health","smoke"): req["request_id"]=RID
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(200 if op=="smoke" else 30)
        s.connect(SOCKET)
        s.sendall((json.dumps(req)+"\n").encode())
        with s.makefile("rb") as f:
            raw=f.readline(1024*1024+1)
    if len(raw)>1024*1024 or not raw.endswith(b"\n"):
        raise RuntimeError("invalid response")
    return json.loads(raw)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=["health","smoke","status","submit","retrieve"])
    p.add_argument("--out",type=pathlib.Path)
    a=p.parse_args()
    if a.operation=="submit":
        r=call("submit",plan_git_blob=PLAN,source_inventory_digest=SOURCE)
    elif a.operation=="retrieve":
        if a.out is None: raise ValueError("--out required")
        r=call("result")
        if r.get("request_id")!=RID or r.get("source_inventory_digest")!=SOURCE or r.get("plan_git_blob")!=PLAN:
            raise RuntimeError("result unavailable or identity mismatch")
        data=bytearray()
        expected=r["combined_log_sha256"]
        while True:
            c=call("diagnostics",offset=len(data),limit=65536)
            if c.get("offset")!=len(data) or c.get("combined_log_sha256")!=expected:
                raise RuntimeError("diagnostic identity mismatch")
            raw=base64.b64decode(c["base64"],validate=True)
            data.extend(raw)
            if c["next_offset"]!=len(data) or len(data)>32*1024*1024:
                raise RuntimeError("diagnostic range mismatch")
            if len(data)==c["total_bytes"]: break
            if not raw or len(data)>c["total_bytes"]: raise RuntimeError("incomplete diagnostic stream")
        if hashlib.sha256(data).hexdigest()!=expected:
            raise RuntimeError("diagnostic hash mismatch")
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"result.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
        (a.out/"combined.log").write_bytes(data)
    else:
        r=call(a.operation)
    print(json.dumps(r,sort_keys=True))
    return 1 if r.get("status")=="BLOCKED" else 0

if __name__=="__main__":
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,RuntimeError,TypeError) as e:
        print("NETCUP_RELAY_BLOCKED:",type(e).__name__,file=sys.stderr)
        sys.exit(1)
