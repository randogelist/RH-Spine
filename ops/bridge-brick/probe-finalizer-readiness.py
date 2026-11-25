#!/usr/bin/env python3
"""Read-only finalizer readiness probe. No Lean, Lake, signing, or deployment."""
import hashlib, json, os, pathlib, pwd, socket, stat, subprocess, time
HOST="v2202607376101477840"
CONFIG=pathlib.Path("finalization-candidates/FD-FC-PGRH/FINAL-0001/finalizer-profile-candidate.json")
BLOB="f73ec1c69e02cae23c4ef0a2ed39d677e5d9fa18"
OUT=pathlib.Path("ci-results/fd-fc-pgrh-finalizer-preflight")
ENV={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C",
     "GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1",
     "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1",
     "GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def git(p,*args):
    q=subprocess.run(["/usr/bin/git","-C",str(p),"-c","core.hooksPath=/dev/null",
        "-c","core.fsmonitor=false",*args],capture_output=True,check=True,timeout=60,env=ENV)
    return q.stdout.decode()
def measure(root):
    need(root.is_dir() and not root.is_symlink(),"invalid dependency root")
    stack=[root]; counts={"files":0,"bytes":0,"olean":0,"ilean":0,
                         "symlinks":0,"nonregular":0,"runner_writable_regular_files":0}
    # Metadata only: do not imply that file contents match a trusted baseline.
    while stack:
        d=stack.pop()
        with os.scandir(d) as entries:
            for e in entries:
                st=e.stat(follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode): stack.append(pathlib.Path(e.path))
                elif stat.S_ISLNK(st.st_mode): counts["symlinks"]+=1
                elif stat.S_ISREG(st.st_mode):
                    counts["files"]+=1; counts["bytes"]+=st.st_size
                    counts["olean"]+=e.name.endswith(".olean")
                    counts["ilean"]+=e.name.endswith(".ilean")
                    counts["runner_writable_regular_files"]+=os.access(e.path,os.W_OK)
                else: counts["nonregular"]+=1
    counts.update(root_uid=root.stat().st_uid,root_mode=oct(stat.S_IMODE(root.stat().st_mode)),
                  mount_read_only=bool(os.statvfs(root).f_flag & os.ST_RDONLY),
                  root_writable_by_runner=os.access(root,os.W_OK))
    return counts
def metadata(p):
    # Check existence/ownership only; never read activation or signing keys.
    try: s=p.lstat()
    except FileNotFoundError: return {"present":False}
    except PermissionError: return {"present":None,"reason":"INACCESSIBLE"}
    return {"present":True,"uid":s.st_uid,"mode":oct(stat.S_IMODE(s.st_mode)),
            "symlink":stat.S_ISLNK(s.st_mode)}
def main():
    need(socket.gethostname()==HOST and os.getuid()==1001 and os.getenv("GITHUB_ACTIONS")=="true","wrong host")
    raw=CONFIG.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==BLOB,"profile blob mismatch")
    c=json.loads(raw); need(c["enabled"] is False,"must remain disabled")
    s=c["source"]; src=pathlib.Path(s["staged_checkout"])
    need(src.is_dir() and not src.is_symlink(),"missing source")
    need(git(src,"rev-parse","HEAD").strip()==s["commit"] and git(src,"rev-parse","HEAD^{tree}").strip()==s["tree"],"source pin mismatch")
    need(git(src,"status","--porcelain","--untracked-files=all")=="" and
         set(git(src,"ls-files","-z").strip("\0").split("\0"))==set(s["tracked_file_sha256"]),
         "source tree not clean or inventory mismatch")
    for n,h in s["tracked_file_sha256"].items():
        f=src/n
        need(f.is_file() and not f.is_symlink() and sha(f)==h,"source hash mismatch "+n)
    e=c["environment"]; tc=pathlib.Path(e["observed_toolchain_root"])
    need(sha(tc/"bin/lean")==e["compiler_sha256"],"compiler digest mismatch")
    need((src/"lean-toolchain").read_text().strip()==e["toolchain"],"toolchain pin mismatch")
    deps={x["name"]:x["rev"] for x in json.loads((src/"lake-manifest.json").read_text())["packages"]}
    need(deps=={x["name"]:x["revision"] for x in e["packages"]},"manifest dependency mismatch")
    rows=[]; t=time.monotonic()
    for p in e["packages"]:
        root=pathlib.Path(e["observed_packages_root"])/p["name"]
        h=git(root,"rev-parse","--verify","HEAD").strip()
        need(h==p["revision"],"package revision mismatch "+p["name"])
        status=git(root,"status","--porcelain","--untracked-files=no")
        row={"name":p["name"],"revision":h,"tracked_source_clean":not bool(status)}
        if p["minimum_olean_count"]:
            row["compiled_tree"]=measure(pathlib.Path(p["build_path"]))
            need(row["compiled_tree"]["olean"]>=p["minimum_olean_count"],"missing cached object")
        rows.append(row)
    i=c["isolation"]
    try:
        account=pwd.getpwnam(i["approved_worker_account"])
        acct={"present":True,"uid":account.pw_uid}
    except KeyError: acct={"present":False}
    m={k:metadata(pathlib.Path(i[k])) for k in
       ("administrator_profile_root","administrator_activation","administrator_attestation","worker_output_root")}
    report={"schema":"netcup-finalizer-readiness-preflight-v1",
            "status":"FINALIZER_READINESS_OBSERVED_NOT_ATTESTED",
            "control_commit":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],"host":HOST,
            "profile_git_blob":BLOB,"source_commit":s["commit"],"source_tree":s["tree"],
            "clean_source_and_all_tracked_hashes_match":True,"native_lean_executable_sha256":e["compiler_sha256"],
            "dependency_revisions_match":True,"packages":rows,"toolchain_tree":measure(tc),
            "inspection_elapsed_seconds":round(time.monotonic()-t,3),
            "dedicated_finalizer_account":acct,"administrator_profile_metadata":m,
            "distribution_bwrap":metadata(pathlib.Path("/usr/bin/bwrap")),
            "trusted_dependency_content_attestation":False,"compiled_dependency_content_hashes_verified":False,
            "trusted_signer_verified":False,"key_material_read":False,
            "actual_finalizer_deployed":False,"finalizer_enabled":False,
            "lean_execution":"NONE","lake_execution":"NONE","kernel_audit":"NONE",
            "final_pass":False,"publication":False}
    OUT.mkdir(parents=True,exist_ok=False)
    (OUT/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
if __name__=="__main__": main()
