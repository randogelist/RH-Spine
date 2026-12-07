#!/usr/bin/env python3
"""Static Netcup cache compatibility and source staging. Does not invoke Lean or Lake."""
import hashlib
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile

HOST = "v2202607376101477840"
ROOT = pathlib.Path("/home/ghrunner")
STAGE = ROOT / "netcup-spines/preflight/FD-FC-PGRH/TEST000001"
PACKET = pathlib.Path("relay-candidates/FD-FC-PGRH/TEST000001")
ROOTS = [
    ROOT / ".cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages",
    ROOT / ".cache/rh-published-rightzf-zeta-direct/riemann-hypothesis/.lake/packages",
]
STATEMENT_BLOB = "1cd1bce93344065936b2b392b23306254e0785ef"
MANIFEST_BLOB = "b4d1ec31575a26b2159ec3a262b482bc051f3f6f"
TOOLCHAIN = "leanprover/lean4:v4.33.1"
TOOLCHAIN_DIR = ROOT / ".elan/toolchains/leanprover--lean4---v4.33.1"
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
GITENV = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"}

def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)

def hashfile(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def gitblob(p):
    b = p.read_bytes()
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def git(root, *args):
    try:
        return subprocess.run(["git","-C",str(root),*args],env=GITENV,
          check=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,
          text=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None

def snapshot(root, expected):
    rows=[]
    for p in expected:
        d=root/p["name"]
        b=d/".lake/build/lib/lean"
        head=git(d,"rev-parse","--verify","HEAD") if d.is_dir() else None
        # A root .olean is only a minimum presence check, not a kernel audit.
        count=sum(1 for _ in b.rglob("*.olean")) if b.is_dir() else 0
        rows.append({"name":p["name"],"expected_revision":p["rev"],
           "actual_revision":head,"revision_matches":head==p["rev"],
           "build_path":str(b),"olean_count":count,
           "has_build":count>0})
    # Cli is a tool dependency; require its Git revision, but allow it to have
    # no compiled library if it was not built by the provider cache.
    ready=all(r["revision_matches"] and (r["has_build"] or r["name"]=="Cli") for r in rows)
    ready=ready and (root/"mathlib/.lake/build/lib/lean/Mathlib.olean").is_file()
    return {"root":str(root),"package_rows":rows,"minimum_checks_pass":ready}

def main():
    require(socket.gethostname()==HOST,"wrong machine")
    require(os.environ.get("GITHUB_ACTIONS")=="true","expected static relay")
    repo=pathlib.Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    packet=repo/PACKET
    profile=json.loads((packet/"cache-profile.json").read_text())
    require(profile["allow_compilation"] is False,"static stage must be disabled")
    source=packet/"pinned-upstream/Statements.lean"
    manifest=packet/"pinned-upstream/lake-manifest.json"
    tc=packet/"pinned-upstream/lean-toolchain"
    require(gitblob(source)==STATEMENT_BLOB,"Statements Git blob mismatch")
    require(gitblob(manifest)==MANIFEST_BLOB,"manifest Git blob mismatch")
    require(tc.read_text().strip()==TOOLCHAIN,"toolchain pin mismatch")
    expected=json.loads(manifest.read_text())["packages"]
    require(len(expected)==9 and all(HEX40.fullmatch(p["rev"]) for p in expected),"bad package pins")
    require([{"name":p["name"],"revision":p["rev"],"url":p["url"]} for p in expected]==profile["package_revisions"],"profile/manifest mismatch")
    binary=TOOLCHAIN_DIR/"bin/lean"
    toolchain_present=binary.is_file() and (TOOLCHAIN_DIR/"lib/lean/Init.olean").is_file()
    toolchain_hash=hashfile(binary) if toolchain_present else None
    candidates=[snapshot(r,expected) for r in ROOTS]
    selected=next((x for x in candidates if x["minimum_checks_pass"]),None)
    inputs={"Statements.lean":source,"upstream-lake-manifest.json":manifest,
      "lean-toolchain":tc,"ConditionalSpine.lean":packet/"project/ConditionalSpine.lean",
      "Audit.lean":packet/"project/Audit.lean","cache-profile.json":packet/"cache-profile.json"}
    require(all(p.is_file() and not p.is_symlink() for p in inputs.values()),"missing input")
    inventory={name:hashfile(p) for name,p in inputs.items()}
    digest=hashlib.sha256((json.dumps(inventory,sort_keys=True,separators=(",",":"))+"\n").encode()).hexdigest()
    # Stage exact source bytes, not an executable request. No READY marker.
    STAGE.mkdir(parents=True,exist_ok=True)
    dest=STAGE/digest
    if not dest.exists():
        tmp=pathlib.Path(tempfile.mkdtemp(prefix=".stage-",dir=STAGE))
        try:
            for name,p in inputs.items():
                shutil.copyfile(p,tmp/name)
            require(all(hashfile(tmp/n)==h for n,h in inventory.items()),"staging hash mismatch")
            # Atomic rename, never replace an existing digest.
            os.rename(tmp,dest)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
    require(dest.is_dir() and not dest.is_symlink(),"unsafe destination")
    require(set(p.name for p in dest.iterdir())==set(inventory),"unexpected staged files")
    require(all(hashfile(dest/n)==h for n,h in inventory.items()),"existing staging hash mismatch")
    build_paths=[r["build_path"] for r in selected["package_rows"] if r["has_build"]] if selected else []
    report={
      "schema":"netcup-pinned-cache-attachment-static-v1",
      "status":"NETCUP_PINNED_CACHE_ATTACHMENT_STATIC_PASS" if selected and toolchain_present else "NETCUP_PINNED_CACHE_ATTACHMENT_BLOCKED",
      "test_id":"TEST000001","hostname":HOST,
      "control_commit":os.environ["GITHUB_SHA"],"github_run_id":os.environ["GITHUB_RUN_ID"],
      "staged_source_path":str(dest),"staged_source_bytes":sum(p.stat().st_size for p in inputs.values()),
      "source_inventory_sha256":inventory,"source_inventory_digest":digest,
      "upstream_statements_blob":STATEMENT_BLOB,"upstream_manifest_blob":MANIFEST_BLOB,
      "toolchain_path":str(TOOLCHAIN_DIR),"toolchain_present":toolchain_present,"lean_executable_sha256":toolchain_hash,
      "candidate_cache_profiles":candidates,"selected_packages_root":selected["root"] if selected else None,
      "dependency_search_paths":build_paths,"provider_build_path_included":False,
      "dependency_binary_bytes_copied":0,"dependency_builds_run":0,
      "attachment_kind":"ABSOLUTE_PATH_REFERENCES_ONLY",
      "read_only_mount_established":False,"full_binary_content_hashes_verified":False,
      "worker_isolation_verified":False,"compiler_import_test_run":False,
      "work_request_submitted":False,"ready_marker_created":False,
      "lean_execution":"NONE","lake_execution":"NONE","evidence_promotion":"NONE",
      "classification_ceiling":"STATIC_INFRASTRUCTURE_ONLY"
    }
    out=repo/"ci-results/netcup-pinned-cache-attachment"
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
    require(selected and toolchain_present,"no matching complete minimum cache profile")

if __name__=="__main__":
    try:
        main()
    except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print("NETCUP_CACHE_PREFLIGHT_BLOCKED:",type(e).__name__,str(e),file=sys.stderr)
        sys.exit(1)
