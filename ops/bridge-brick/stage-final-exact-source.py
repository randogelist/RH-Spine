#!/usr/bin/env python3
"""Materialize an exact shallow Git checkout from authenticated API objects.
No Git network, no Lean/Lake, no activation, no signature generation.
"""
import datetime, hashlib, json, os, pathlib, re, socket, stat, subprocess, tempfile

HOST="v2202607376101477840"
UID=1001
REPO="randogelist/Finite-Dirichlet-Factorization-Closure-of-GRH"
COMMIT="33cae6737d1bdb47692d1eeb94bb6cc98701d95b"
TREE="34fb7b1f24f863d2c272689ca3a57e74ba44ad45"
PROVIDER="907982e75e97f285a5461cba0ed2511122698be6"
MANIFEST_BLOB="eb2cc66d8a2feddab4176b7c505c5bf3243ecdca"
PACK=pathlib.Path("finalization-candidates/FD-FC-PGRH/FINAL-0001/source-objects")
BASE=pathlib.Path("/home/ghrunner/netcup-spines/preflight/FD-FC-PGRH/FINAL-0001")
DEST=BASE/COMMIT
MAX=2*1024*1024
ENV={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LC_ALL":"C",
     "GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1",
     "GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0",
     "GIT_NO_REPLACE_OBJECTS":"1","GIT_NO_LAZY_FETCH":"1"}
def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def sha256(x): return hashlib.sha256(x).hexdigest()
def object_hash(kind,x): return hashlib.sha1(kind.encode()+b" "+str(len(x)).encode()+b"\0"+x).hexdigest()
def read(p,limit=MAX):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_size<=limit,"bad data file")
        x=f.read(limit+1)
        need(len(x)<=limit,"data file too big")
        return x
def private_dir(p):
    p.mkdir(mode=0o700,exist_ok=True)
    s=p.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==UID and not s.st_mode&0o077,"not private directory")
def path_ok(n):
    p=pathlib.PurePosixPath(n)
    need(isinstance(n,str) and not p.is_absolute() and n==p.as_posix() and
         all(x not in ("",".","..",".git") for x in n.split("/")) and
         "\\" not in n and "\n" not in n and "\0" not in n,"unsafe source path")
def git(where,*args,data=None):
    cmd=["/usr/bin/git","-C",str(where),"-c","core.hooksPath=/dev/null",
         "-c","core.autocrlf=false","-c","protocol.file.allow=never",*args]
    q=subprocess.run(cmd,input=data,capture_output=True,timeout=30,env=ENV)
    need(q.returncode==0,"Git static operation failed: "+str(args[0])+" "+q.stderr.decode(errors="replace")[:1000])
    return q.stdout
def load():
    raw=read(PACK/"manifest.json")
    need(object_hash("blob",raw)==MANIFEST_BLOB,"source transport manifest blob mismatch")
    m=json.loads(raw)
    need(m["repository"]==REPO and m["commit"]==COMMIT and m["tree"]==TREE and
         m["branch"]=="spine/Spine_0001/top" and m["proof_execution"] is False,"wrong transport target")
    expected={}
    for x in m["tree_entries"]:
        path_ok(x["path"])
        need(x["path"] not in expected and re.fullmatch("[0-9a-f]{40}",x["sha"]),"invalid tree entry")
        need((x["type"],x["mode"]) in (("blob","100644"),("tree","040000")),"unexpected tree object type")
        expected[x["path"]]=x
    values={}
    need(len(m["parts"])==2,"unexpected source parts")
    for i,p in enumerate(m["parts"],1):
        need(p["path"]=="part-"+str(i)+".json","wrong part name")
        raw=read(PACK/p["path"])
        need(object_hash("blob",raw)==p["git_blob"],"part blob mismatch")
        part=json.loads(raw)
        need(part["repository"]==REPO and part["commit"]==COMMIT and part["tree"]==TREE and part["part"]==i,
             "source part identity mismatch")
        for x in part["files"]:
            path_ok(x["path"])
            row=expected[x["path"]]
            value=x["content"].encode("utf-8")
            need(x["path"] not in values and row["type"]=="blob" and x["mode"]==row["mode"]
                 and x["sha"]==row["sha"] and len(value)==x["bytes"]==row["bytes"]
                 and object_hash("blob",value)==x["sha"],"source file bytes mismatch")
            values[x["path"]]=value
    need(set(values)=={n for n,x in expected.items() if x["type"]=="blob"},"incomplete source inventory")
    return m,expected,values
def exact_commit(m):
    c=m["commit_metadata"]
    need(c["verification"]["reason"]=="unsigned" and c["verification"]["signature"] is None,"unsupported signed commit")
    def identity(which):
        v=c[which]
        need(all(isinstance(v[k],str) and "\n" not in v[k] and "\0" not in v[k] for k in ("name","email","date")),"invalid identity")
        dt=datetime.datetime.fromisoformat(v["date"].replace("Z","+00:00"))
        need(dt.tzinfo is not None,"missing timestamp zone")
        return which+" "+v["name"]+" <"+v["email"]+"> "+str(int(dt.timestamp()))+" +0000\n"
    need(all(re.fullmatch("[0-9a-f]{40}",x) for x in c["parents"]),"invalid parent")
    head="tree "+TREE+"\n"+"".join("parent "+x+"\n" for x in c["parents"])+identity("author")+identity("committer")+"\n"
    # Only representation differences allowed here. The original Git hash,
    # not reconstructed semantic metadata, is the acceptance criterion.
    messages=list(dict.fromkeys([c["message"],c["message"]+"\n",c["message"].rstrip("\n")+"\n"]))
    matches=[(head+x).encode() for x in messages if object_hash("commit",(head+x).encode())==COMMIT]
    need(len(matches)==1,"exact Git commit bytes could not be reconstructed")
    return matches[0]
def verify_checkout(dest,expected,values):
    need(dest.is_dir() and not dest.is_symlink(),"missing checkout")
    need(git(dest,"rev-parse","HEAD").decode().strip()==COMMIT and
         git(dest,"rev-parse","HEAD^{tree}").decode().strip()==TREE,"commit/tree mismatch")
    need(git(dest,"status","--porcelain","--untracked-files=all")==b"","checkout not clean")
    rows=git(dest,"ls-tree","-rz","-t","HEAD").split(b"\0")
    actual={}
    for entry in rows:
        if not entry: continue
        meta,n=entry.split(b"\t",1)
        mode,kind,h=meta.decode().split()
        actual[n.decode()]={"mode":mode,"type":kind,"sha":h}
    need(actual=={k:{f:v[f] for f in ("mode","type","sha")} for k,v in expected.items()},"Git tree member mismatch")
    hashes={}
    for n,value in values.items():
        raw=read(dest/n)
        need(raw==value,"working tree bytes mismatch")
        hashes[n]=sha256(raw)
    return hashes
def main():
    need(socket.gethostname()==HOST and os.getuid()==UID and os.getenv("GITHUB_ACTIONS")=="true","wrong staging environment")
    m,expected,values=load()
    commit_raw=exact_commit(m)
    private_dir(BASE)
    if not DEST.exists():
        tmp=pathlib.Path(tempfile.mkdtemp(prefix="exact-source-",dir=BASE))
        git(tmp,"init","--quiet","--object-format=sha1","--template=")
        git(tmp,"config","core.autocrlf","false")
        git(tmp,"config","core.hooksPath","/dev/null")
        for n,v in sorted(values.items()):
            h=git(tmp,"hash-object","-w","--stdin",data=v).decode().strip()
            need(h==expected[n]["sha"],"Git blob mismatch")
            git(tmp,"update-index","--add","--cacheinfo","100644,"+h+","+n)
        actual_tree=git(tmp,"write-tree").decode().strip()
        need(actual_tree==TREE,"Git tree reconstruction mismatch")
        h=git(tmp,"hash-object","-w","-t","commit","--stdin",data=commit_raw).decode().strip()
        need(h==COMMIT,"Git commit reconstruction mismatch")
        (tmp/".git/shallow").write_text(COMMIT+"\n")
        git(tmp,"checkout","--quiet","--detach",COMMIT)
        verify_checkout(tmp,expected,values)
        # This checkout contains exact objects; no invented commit or missing
        # parent pretended to be full history. The shallow boundary is explicit.
        tmp.rename(DEST)
    hashes=verify_checkout(DEST,expected,values)
    work=json.loads(values["evidence/work/NETCUP_WORK_PASS_45540466620.json"])
    need(work["classification"]=="NETCUP_WORK_PASS" and work["checkpoint"]=="SPINE_COMPILED","missing work evidence")
    tested=work["result"]["exact_source_file_hashes"]
    for name in ("Statements.lean","ConditionalSpine.lean","Audit.lean","lean-toolchain"):
        need(hashes[name]==tested[name],"tested source hash mismatch: "+name)
    need(json.loads(values["WORKFLOW_PROVIDER.json"])["commit"]==PROVIDER,"workflow provider mismatch")
    pins={x["name"]:x["rev"] for x in json.loads(values["lake-manifest.json"])["packages"]}
    need(pins==work["result"]["dependency_package_revisions"],"manifest dependency revision mismatch")
    report={"schema":"netcup-clean-exact-source-staging-v1","status":"NETCUP_CLEAN_EXACT_SOURCE_STAGED",
            "host":HOST,"control_commit":os.environ["GITHUB_SHA"],"github_run_id":os.environ["GITHUB_RUN_ID"],
            "repository":REPO,"branch":"spine/Spine_0001/top","source_commit":COMMIT,
            "source_tree":TREE,"checkout":str(DEST),"shallow_checkout":True,"git_status_clean":True,
            "source_transport_manifest_blob":MANIFEST_BLOB,"all_git_objects_matched":True,
            "source_file_sha256":hashes,"lake_manifest_sha256":hashes["lake-manifest.json"],
            "toolchain":values["lean-toolchain"].decode().strip(),"dependency_revisions":pins,
            "tested_source_hashes_match":True,"previous_work_result_sha256":work["relay"]["result_sha256"],
            "lean_execution":"NONE","lake_execution":"NONE","finalizer_activated":False,
            "signer_verified":False,"final_pass":False,"publication":False}
    out=pathlib.Path("ci-results/netcup-final-source-stage")
    out.mkdir(parents=True,exist_ok=False)
    (out/"receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True))
    print(report["status"])
if __name__=="__main__": main()
