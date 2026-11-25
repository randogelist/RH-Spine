#!/usr/bin/env python3
"""Disabled fixed FINAL-0001 finalizer candidate. Not a deployed service.

No execution or signing is possible in this release. Future reviewed
activation requires an independently managed, administrator-controlled
service, authenticated dependency baseline and signer. Never from CI.
"""
import argparse, gzip, hashlib, hmac, io, json, os, pathlib, pwd, re
import socket, stat, subprocess, tarfile, tempfile, time

FINAL_ENABLED = False
HOST = "v2202607376101477840"
RID = "FD-FC-PGRH-FINAL-0001"
PROFILE_BLOB = "f73ec1c69e02cae23c4ef0a2ed39d677e5d9fa18"
CONF = pathlib.Path("/etc/netcup-spine-finalizer")
ROOT = pathlib.Path("/srv/netcup-spine-finalizer/FINAL-0001")
OUT = pathlib.Path("/var/lib/netcup-spine-finalizer/FINAL-0001")
PROFILE = CONF/"FINAL-0001-profile.json"
ACTIVATION = CONF/"FINAL-0001.json"
ATTESTATION = CONF/"FINAL-0001-dependencies.json"
KEY = CONF/"keys/FINAL-0001.key"
BWRAP = pathlib.Path("/usr/bin/bwrap")
MODULES = ("Statements","ConditionalSpine","Audit")
NS = "FiniteDirichletFactorizationClosure."
TYPES = {
 "FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH":"FRONTIER_PUBLISHED → FiniteDirichletFactorizationGRH",
 "FINITE_DIRICHLET_FACTORIZATION_GRH_IMP_FRONTIER_PUBLISHED":"FiniteDirichletFactorizationGRH → FRONTIER_PUBLISHED",
 "FINITE_DIRICHLET_FACTORIZATION_GRH_IFF_FRONTIER_PUBLISHED":"FiniteDirichletFactorizationGRH ↔ FRONTIER_PUBLISHED",
 "conditionalSpine":"FRONTIER_PUBLISHED → FiniteDirichletFactorizationGRH"}
STANDARD={"propext","Classical.choice","Quot.sound"}
ENV={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C",
 "GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1","GIT_OPTIONAL_LOCKS":"0",
 "GIT_NO_REPLACE_OBJECTS":"1","GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def pretty(x): return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()
def canonical(x): return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def read(p,limit=64*1024*1024):
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size<=limit,"invalid regular member")
        data=f.read(limit+1)
    need(len(data)<=limit,"member too large")
    return data
def hash_file(p):
    h=hashlib.sha256()
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        a=os.fstat(f.fileno())
        need(stat.S_ISREG(a.st_mode),"nonregular profile member")
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
        z=os.fstat(f.fileno())
        need((a.st_size,a.st_mtime_ns,a.st_ino,a.st_dev)==(z.st_size,z.st_mtime_ns,z.st_ino,z.st_dev),"content changed while hashing")
    return h.hexdigest()
def controlled(p):
    need(p.is_absolute(),"absolute trusted path required")
    for x in (p,*p.parents):
        s=x.lstat()
        need(s.st_uid==0 and not stat.S_ISLNK(s.st_mode) and not s.st_mode&0o022
             and not os.access(x,os.W_OK),"non-administrator-controlled path: "+str(x))
def name_ok(n):
    need(isinstance(n,str) and 0<len(n)<=1024 and "\\" not in n and "\0" not in n
         and not n.startswith("/") and all(x not in ("",".","..") for x in n.split("/")),"unsafe member")
    return n
def inventory(root):
    controlled(root); rows=[]
    for directory,dirs,files in os.walk(root,followlinks=False):
        for n in sorted(dirs+files):
            p=pathlib.Path(directory)/n; rel=name_ok(p.relative_to(root).as_posix()); s=p.lstat()
            need(s.st_uid==0,"runner-owned object in trusted snapshot")
            if stat.S_ISLNK(s.st_mode):
                t=os.readlink(p)
                need(not os.path.isabs(t) and p.resolve(strict=True).is_relative_to(root),"external symlink")
                rows.append([rel,"link",t])
            else:
                need(not s.st_mode&0o022 and not os.access(p,os.W_OK),"mutable snapshot member")
                if stat.S_ISDIR(s.st_mode): rows.append([rel,"dir",stat.S_IMODE(s.st_mode)])
                else:
                    need(stat.S_ISREG(s.st_mode),"special snapshot member")
                    rows.append([rel,"file",stat.S_IMODE(s.st_mode),s.st_size,hash_file(p)])
    rows.sort(key=lambda row:row[0])
    return {"sha256":sha(canonical(rows)),"entries":len(rows),
            "regular_bytes":sum(row[3] for row in rows if row[1]=="file")}
def git(root,*args):
    return subprocess.run(["/usr/bin/git","-C",str(root),"-c","safe.directory="+str(root),
      "-c","core.hooksPath=/dev/null","-c","core.fsmonitor=false",*args],
      capture_output=True,check=True,timeout=60,env=ENV).stdout
def source_values(c):
    root=ROOT/"checkout"; controlled(root); inventory(root/".git")
    s=c["source"]
    need(git(root,"rev-parse","HEAD").decode().strip()==s["commit"] and
         git(root,"rev-parse","HEAD^{tree}").decode().strip()==s["tree"],"exact source commit/tree mismatch")
    need(git(root,"status","--porcelain","--untracked-files=all")==b"","dirty source")
    expected=s["tracked_file_sha256"]; actual=set()
    for directory,dirs,files in os.walk(root,followlinks=False):
        if pathlib.Path(directory)==root and ".git" in dirs: dirs.remove(".git")
        for n in dirs: controlled(pathlib.Path(directory)/n)
        for n in files:
            p=pathlib.Path(directory)/n;controlled(p);actual.add(p.relative_to(root).as_posix())
    need(actual==set(expected)==set(git(root,"ls-files","-z").decode().strip("\0").split("\0")),"source inventory mismatch")
    values={n:read(root/n) for n in expected}
    need(all(sha(values[n])==h for n,h in expected.items()),"source content mismatch")
    need(sha(values["lake-manifest.json"])==s["lake_manifest_sha256"],"manifest hash mismatch")
    need(values["lean-toolchain"].decode().strip()==c["environment"]["toolchain"],"toolchain mismatch")
    return values
def authorized():
    need(FINAL_ENABLED,"finalizer release disabled")
    need(socket.gethostname()==HOST and os.getuid()!=0 and os.getuid()!=1001 and
         pwd.getpwuid(os.getuid()).pw_name=="netcup-spine-finalizer","wrong finalizer account")
    need(not os.getenv("GITHUB_ACTIONS") and not os.getenv("RUNNER_TRACKING_ID"),"CI execution forbidden")
    need("/system.slice/netcup-spine-finalizer.service" in pathlib.Path("/proc/self/cgroup").read_text(),
         "independent system service required")
    for path in (PROFILE,ACTIVATION,ATTESTATION,KEY,BWRAP,pathlib.Path(__file__).resolve()): controlled(path)
    raw=read(PROFILE); need(blob(raw)==PROFILE_BLOB,"wrong exact profile")
    c=json.loads(raw); a=json.loads(read(ACTIVATION)); t=json.loads(read(ATTESTATION))
    need(c["request_id"]==RID and c["enabled"] is False,"wrong candidate")
    need(a.get("schema")=="netcup-finalizer-activation-v1" and a.get("enabled") is True and
         a.get("request_id")==RID and a.get("profile_git_blob")==PROFILE_BLOB and
         a.get("finalizer_git_blob")==blob(read(pathlib.Path(__file__).resolve())) and
         a.get("provider_commit")==c["provider_commit"] and a.get("source_commit")==c["source"]["commit"] and
         a.get("source_tree")==c["source"]["tree"] and a.get("explicit_finalization_authorized") is True and
         a.get("publication_authorized") is False and a.get("worker_uid")==os.getuid() and
         a.get("dependency_attestation_sha256")==hash_file(ATTESTATION) and
         isinstance(a.get("trusted_key_id"),str) and bool(a["trusted_key_id"].strip()),"exact activation required")
    pins={x["name"]:x["revision"] for x in c["environment"]["packages"]}
    need(t.get("schema")=="netcup-trusted-dependency-attestation-v1" and
         t.get("profile_git_blob")==PROFILE_BLOB and t.get("toolchain")==c["environment"]["toolchain"] and
         t.get("package_revisions")==pins and t.get("approved_by_administrator") is True and
         isinstance(t.get("trusted_origin_record"),str) and bool(t["trusted_origin_record"].strip()),"trusted dependency origin required")
    key=KEY.lstat(); runner=pwd.getpwnam("ghrunner")
    need(stat.S_ISREG(key.st_mode) and stat.S_IMODE(key.st_mode)==0o440 and
         key.st_gid not in os.getgrouplist(runner.pw_name,runner.pw_gid) and
         "system.posix_acl_access" not in os.listxattr(KEY),"signer key not separated")
    return c,a,t
def check_environment(c,t):
    tc=ROOT/"toolchain"
    need(hash_file(tc/"bin/lean")==c["environment"]["compiler_sha256"],"compiler bytes mismatch")
    libs=[(x["name"],ROOT/"deps"/x["name"]) for x in c["environment"]["packages"] if x["minimum_olean_count"]]
    roots={"toolchain":tc,**{"deps/"+n:path for n,path in libs}}
    observed={n:inventory(path) for n,path in roots.items()}
    need(observed==t.get("components"),"content attestation mismatch")
    return tc,libs,observed
def sandbox(tc,libs,src,out):
    cmd=[str(BWRAP),"--unshare-all","--cap-drop","ALL","--die-with-parent","--new-session",
         "--clearenv","--proc","/proc","--dev","/dev","--tmpfs","/tmp","--dir","/deps",
         "--ro-bind",str(tc),"/toolchain","--ro-bind",str(src),"/src","--bind",str(out),"/out",
         "--chdir","/src","--setenv","HOME","/tmp","--setenv","TMPDIR","/tmp",
         "--setenv","PATH","/toolchain/bin:/usr/bin:/bin",
         "--setenv","LEAN_PATH",":".join(["/out"]+["/deps/"+n for n,_ in libs])]
    for name in ("/usr/bin","/usr/lib","/usr/lib64","/bin","/lib","/lib64","/etc/ld.so.cache"):
        path=pathlib.Path(name)
        if path.is_symlink(): cmd.extend(["--symlink",os.readlink(path),name])
        elif path.exists(): cmd.extend(["--ro-bind",name,name])
    for n,path in libs: cmd.extend(["--ro-bind",str(path),"/deps/"+n])
    return cmd
def smoke(prefix,libs,out):
    code="""import json,os,pathlib,socket,sys
paths=['/src','/toolchain']+sys.argv[1:]
p=pathlib.Path('/out/synthetic');p.write_text('fixture')
print(json.dumps({'readonly':all(os.statvfs(x).f_flag&os.ST_RDONLY for x in paths),
'network':os.readlink('/proc/self/ns/net'),'interfaces':[x[1] for x in socket.if_nameindex()],
'output':p.read_text()=='fixture','runner_home':pathlib.Path('/home/ghrunner').exists(),
'key_visible':pathlib.Path('/etc/netcup-spine-finalizer').exists()}))
"""
    q=subprocess.run(prefix+["/usr/bin/python3","-I","-c",code]+["/deps/"+n for n,_ in libs],
                     capture_output=True,check=True,timeout=60,env=ENV)
    result=json.loads(q.stdout)
    need(result["readonly"] and result["network"]!=os.readlink("/proc/self/ns/net") and
         set(result["interfaces"])<= {"lo"} and result["output"] and not result["runner_home"] and
         not result["key_visible"],"sandbox smoke blocked")
    (out/"synthetic").unlink();need(not list(out.iterdir()),"output not fresh")
    return result
def parse_audit(text):
    reports={}
    for n,typ in TYPES.items():
        full=NS+n
        ms=list(re.finditer(r"(?m)^theorem "+re.escape(full)+r"\s*:\s*([^=]+?)\s*:=",text))
        need(len(ms)==1,"missing/ambiguous printed type "+n)
        actual=" ".join(ms[0].group(1).split());need(actual==typ,"wrong theorem type "+n)
        ms=list(re.finditer(r"(?m)^'"+re.escape(full)+r"'\s+depends on axioms:\s*(\[[^\]]*\])",text))
        need(len(ms)==1,"missing axiom audit "+n)
        axioms=[x.strip() for x in ms[0].group(1)[1:-1].split(",") if x.strip()]
        need(len(axioms)==3 and set(axioms)==STANDARD,"nonstandard axiom surface")
        reports[n]={"theorem":full,"type_as_printed":actual,"axioms":axioms}
    return reports
def verify_bundle(path,expected):
    seen=set()
    with tarfile.open(path,"r:gz") as tar:
        for m in tar:
            n=name_ok(m.name)
            need(m.isfile() and n not in seen and n in expected,"unexpected archive member")
            need(m.size==len(expected[n]) and tar.extractfile(m).read()==expected[n],"member bytes mismatch")
            seen.add(n)
    need(seen==set(expected),"missing archive member")
def make_bundle(path,values):
    need(len(values)<=128 and "manifest.json" not in values,"invalid member inventory")
    for n,data in values.items(): name_ok(n);need(isinstance(data,bytes),"invalid bytes")
    man={"schema":"spinal-composable-member-inventory-v1",
         "members":[{"path":n,"sha256":sha(data),"bytes":len(data)} for n,data in sorted(values.items())]}
    all_values={**values,"manifest.json":pretty(man)}
    with path.open("xb") as raw:
        with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as gz:
            with tarfile.open(fileobj=gz,mode="w",format=tarfile.USTAR_FORMAT) as tar:
                for n,data in sorted(all_values.items()):
                    m=tarfile.TarInfo(n);m.size=len(data);m.mtime=0;m.mode=0o444
                    tar.addfile(m,io.BytesIO(data))
        raw.flush();os.fsync(raw.fileno())
    verify_bundle(path,all_values);return man
def finalize():
    c,a,t=authorized()
    source=source_values(c);tc,libs,deps=check_environment(c,t)
    need(OUT.is_dir() and not OUT.is_symlink() and OUT.stat().st_uid==os.getuid() and
         not OUT.stat().st_mode&0o077,"private output missing")
    need(not (OUT/"final").exists(),"already finalized")
    with (OUT/"started.json").open("xb") as f:
        f.write(pretty({"request_id":RID,"source_commit":c["source"]["commit"]}))
    job=pathlib.Path(tempfile.mkdtemp(prefix="final-build-",dir=OUT))
    src=job/"source";out=job/"out";src.mkdir();out.mkdir()
    for m in MODULES: (src/(m+".lean")).write_bytes(source[m+".lean"])
    prefix=sandbox(tc,libs,src,out);sm=smoke(prefix,libs,out)
    records=[];logs={}
    for m in MODULES:
        argv=["/toolchain/bin/lean","--root=/src","-DwarningAsError=true",
              "-o","/out/"+m+".olean","-i","/out/"+m+".ilean","/src/"+m+".lean"]
        start=time.monotonic()
        with (job/(m+".log")).open("xb") as f:
            q=subprocess.run(prefix+argv,stdout=f,stderr=subprocess.STDOUT,timeout=600,env=ENV)
        records.append({"module":m,"argv":argv,"returncode":q.returncode,"seconds":round(time.monotonic()-start,3)})
        need(q.returncode==0,"fresh build failed at "+m)
        logs[m]=read(job/(m+".log"))
    reports=parse_audit(logs["Audit"].decode())
    need(source_values(c)==source and check_environment(c,t)[2]==deps,"source or dependencies changed")
    for m in MODULES: need(read(src/(m+".lean"))==source[m+".lean"],"compiler snapshot changed")
    expected={m+ext for m in MODULES for ext in (".olean",".ilean")}
    need(set(x.name for x in out.iterdir())==expected,"compiled inventory mismatch")
    bins={"lib/lean/"+n:read(out/n) for n in sorted(expected)}
    need(all(bins.values()),"empty binary member")
    values={**{"source/"+n:b for n,b in source.items()},**bins,
         "lean-toolchain":source["lean-toolchain"],"lake-manifest.json":source["lake-manifest.json"],
         "audit/exact-type.txt":pretty(reports),"audit/axioms.txt":pretty({n:r["axioms"] for n,r in reports.items()}),
         "audit/checker.txt":pretty({"method":"Lean build and exact type/axiom audit","kernel_artifact_replay":False,"records":records,"smoke":sm}),
         "audit/file-sha256.txt":pretty({n:sha(b) for n,b in source.items()}),
         "audit/dependency-content-digests.json":pretty(deps),
         "audit/dependency-attestation.json":read(ATTESTATION),
         **{"audit/"+m+".log":b for m,b in logs.items()}}
    envelope=job/"envelope";envelope.mkdir()
    bundle=envelope/"bundle.tar.gz";make_bundle(bundle,values)
    s=c["source"];e=c["environment"];target=c["target"]
    receipt={"schema":"netcup-final-pass-receipt-v1","receipt_id":RID,"repository":s["repository"],
             "branch":s["branch"],"source_commit":s["commit"],"source_tree":s["tree"],
             "toolchain":e["toolchain"],"lake_manifest_sha256":s["lake_manifest_sha256"],
             "mathlib_revision":next(x["revision"] for x in e["packages"] if x["name"]=="mathlib"),
             "target_module":target["module"],"theorem":target["theorem"],"exact_type":target["exact_type"],
             "source_endpoint":target["source_endpoint"],"destination_endpoint":target["destination_endpoint"],
             "axioms":reports["conditionalSpine"]["axioms"],
             "source_files":[{"path":n,"sha256":sha(b)} for n,b in sorted(source.items())],
             "binary_members":[{"path":n,"sha256":sha(b),"bytes":len(b)} for n,b in sorted(bins.items())],
             "bundle_sha256":hash_file(bundle),"bundle_bytes":bundle.stat().st_size,"result":"PASS",
             "provider_commit":c["provider_commit"],"profile_git_blob":PROFILE_BLOB,
             "trusted_key_id":a["trusted_key_id"],"dependency_attestation_sha256":hash_file(ATTESTATION),
             "fresh_project_modules":True,"work_binary_reuse":False,
             "explicit_grh_hypothesis":True,"upstream_witness_admitted":False,
             "artifact_kernel_replay_performed":False,"published":False,"sealed":False}
    raw=pretty(receipt);key=read(KEY,4096);need(len(key)>=32,"invalid signer key")
    (envelope/"receipt.json").write_bytes(raw)
    (envelope/"receipt.hmac").write_text(hmac.new(key,raw,hashlib.sha256).hexdigest()+"\n")
    need(not (OUT/"final").exists(),"already finalized");envelope.rename(OUT/"final")
    print(json.dumps({"status":"NETCUP_FINAL_PASS","receipt_id":RID,
                      "bundle_sha256":receipt["bundle_sha256"],"published":False},sort_keys=True))
def selftest():
    checks=[]
    need(FINAL_ENABLED is False,"fixture requires disabled release")
    try: authorized()
    except RuntimeError as e: need(str(e)=="finalizer release disabled","wrong disabled gate")
    else: raise RuntimeError("activation gate broken")
    checks.append("hard_disabled_gate")
    text="\n".join("theorem "+NS+n+" : "+typ+" :=\nfixture\n'"+NS+n+
       "' depends on axioms: [propext,\n Classical.choice,\n Quot.sound]" for n,typ in TYPES.items())
    need(len(parse_audit(text))==4,"fixture type parser failed");checks.append("four_type_axiom_reports")
    for bad in (text.replace("Quot.sound","sorryAx",1),text.replace("FRONTIER_PUBLISHED → FiniteDirichletFactorizationGRH","True",1)):
        try: parse_audit(bad)
        except RuntimeError: pass
        else: raise RuntimeError("bad audit accepted")
    checks.append("type_axiom_mismatch_rejection")
    with tempfile.TemporaryDirectory(prefix="final-envelope-fixture-") as d:
        root=pathlib.Path(d);v={"source/fixture.txt":b"synthetic","audit/checker.txt":b"no Lean"}
        p=root/"fixture.tar.gz";m=make_bundle(p,v)
        verify_bundle(p,{**v,"manifest.json":pretty(m)});checks.append("archive_members")
        try: verify_bundle(p,{**v,"source/fixture.txt":b"altered","manifest.json":pretty(m)})
        except RuntimeError: pass
        else: raise RuntimeError("bad archive accepted")
        checks.append("archive_tamper_rejection")
        try: make_bundle(root/"invalid.tar.gz",{"../escape":b"fixture"})
        except RuntimeError: pass
        else: raise RuntimeError("unsafe archive accepted")
        checks.append("archive_path_rejection")
    print(json.dumps({"schema":"netcup-finalizer-synthetic-validation-v1","status":"FINALIZER_STATIC_FIXTURE_PASS",
       "checks":checks,"finalizer_enabled":False,"lean_execution":"NONE","lake_execution":"NONE",
       "kernel_audit":"NONE","actual_final_receipt_generated":False,"key_material_read":False,
       "final_pass":False,"publication":False},sort_keys=True))
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("synthetic-test","finalize"))
    args=parser.parse_args()
    if args.operation=="synthetic-test": selftest()
    else: finalize()
if __name__=="__main__": main()
