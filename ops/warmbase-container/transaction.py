#!/usr/bin/env python3
"""External-only persistent verifier, SOLOBOLO pilot. No host Lean fallback."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

BOOTSTRAP = "676f565740c29d9a97c67340bf37289fe33b77b6"
BOOTSTRAP_RUN = "45164032347"
SEED_CHANNEL = "solobolo-local-spine"
SEED_KEY = "60ff725345b4b4c9eb4142211ba360d03456607dfa185c59547ad3baa505e13d"
BRANCH = "ci/warmbase-v2-solobolo-pilot"
REPO = "randogelist/RH-Spine"
TREE_PIN = "40e56bab026552e089d7afcfeff08d2defb9c005"
MATHLIB_PIN = "0df444a360eaa60ab8c11dca51a86af692955474"
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FAIL_PROBE = "import Local_spine.ConditionalClosure\n\nexample : True := (0 : Nat)\n"
FIX_PROBE = "import Local_spine.ConditionalClosure\n\nexample : True := True.intro\n"

class Blocked(Exception):
    def __init__(self, status, message, raw=None, code=30):
        super().__init__(message)
        self.status, self.raw, self.code = status, raw, code

def run(args, cwd=None, check=True):
    p = subprocess.run([str(a) for a in args], cwd=cwd, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if check and p.returncode:
        raise Blocked("INFRASTRUCTURE_FAILURE", f"{args[0]} failed: {p.stdout[-4000:]}",
                      p.returncode)
    return p

def atomic_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, path)

def load(path):
    return json.loads(path.read_text()) if path.exists() else None

def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check)

def ancestor(a, b, cwd):
    return git("merge-base", "--is-ancestor", a, b, cwd=cwd, check=False).returncode == 0

def diagnostics(log):
    if not log.exists():
        return []
    content = log.read_text(errors="replace")
    content = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", content)
    pattern = re.compile(r"(?m)^(?:(?:error|warning|info):\s*)?([^\n:]+\.lean):(\d+):(\d+)(?:-(?:\d+:)?\d+)?:\s*(?:error:\s*)?(.*)")
    found = list(pattern.finditer(content))
    result = []
    for i, m in enumerate(found):
        end = found[i+1].start() if i+1 < len(found) else len(content)
        message = content[m.end():end].strip()
        head = m.group(4)
        text = (head + "\n" + message).strip()[:6000]
        if not (m.group(0).startswith("error:") or re.search(r"\berror:|type mismatch|unsolved goals|unknown identifier|unexpected token|tactic.*failed|heartbeat", text, re.I)):
            continue
        result.append({"file":m.group(1).strip(), "line":int(m.group(2)),
                       "column":int(m.group(3)), "message":text})
    if not result:
        result = [{"message":content[-6000:]}] if content else []
    return result[:8]

def classify(ds):
    msg = "\n".join(d.get("message","") for d in ds).lower()
    if "type mismatch" in msg or "application type mismatch" in msg:
        return "TYPE_MISMATCH", 11
    if "unsolved goals" in msg: return "UNSOLVED_GOALS", 12
    if "unknown identifier" in msg or "unknown constant" in msg: return "UNKNOWN_IDENTIFIER", 13
    if "unexpected token" in msg or "syntax" in msg: return "SYNTAX_ERROR", 10
    if "heartbeat" in msg: return "HEARTBEAT_EXHAUSTION", 15
    if "tactic" in msg and "failed" in msg: return "TACTIC_FAILURE", 14
    return "LEAN_FAILURE", 19

def check_sources(work, manifest):
    data = json.loads(manifest.read_text())
    pins = {}
    for pkg in data.get("packages", []):
        if pkg.get("type") != "git":
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Unexpected non-git package: " + str(pkg.get("name")))
        name = pkg["name"]
        rev = pkg["rev"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".",".."):
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Invalid package name")
        d = work / ".lake/packages" / name
        if not d.is_dir() or git("rev-parse", "HEAD", cwd=d).stdout.strip() != rev:
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Revision mismatch: " + name)
        if git("status", "--porcelain", "--untracked-files=no", cwd=d).stdout.strip():
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Modified tracked dependency: " + name)
        pins[name] = rev
    if pins.get("tree") != TREE_PIN or pins.get("mathlib") != MATHLIB_PIN:
        raise Blocked("DEPENDENCY_PIN_FAILURE", "Tree or Mathlib pin mismatch")
    return pins

def copy_tree(src, dst):
    # Reflink when supported, independent copy otherwise. Never hardlink.
    dst.mkdir(parents=True, exist_ok=True)
    run(["cp", "-a", "--reflink=auto", str(src)+"/.", str(dst)+"/"])

def assert_clean(work):
    dirty = git("status", "--porcelain", cwd=work).stdout.splitlines()
    if any(line != "?? lake-manifest.json" for line in dirty):
        raise Blocked("SOURCE_REVISION_MISMATCH", "Unexpected working-tree changes: "+str(dirty[:20]), code=31)

def main():
    phase = sys.argv[1] if len(sys.argv) == 2 else "verify"
    if phase not in {"verify","probe-fail","probe-recover"}:
        raise SystemExit("Invalid phase")
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Linux":
        raise SystemExit("Authorized external Linux workflow only")
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise SystemExit("Pilot branch only")
    checkout = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    branch_id = hashlib.sha256((REPO+"\n"+BRANCH).encode()).hexdigest()[:24]
    container = "rh-spine-wb2-"+branch_id
    root = Path.home()/".cache/rh-spine-branch-containers/v2"/branch_id
    work, state = root/"workspace", root/"state"
    out = checkout/"ci-results"
    out.mkdir(exist_ok=True)
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    state.mkdir(exist_ok=True,mode=0o700)
    lock = open(root/"transaction.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX)
    start = time.monotonic()
    lastgood = state/"LAST_GOOD.json"
    previous = load(state/"LAST_ATTEMPT.json")
    receipt = {"schema":"rh-spine-warmbase-v2/1","repository":REPO,"branch":BRANCH,
               "source_revision":sha,"run_id":run_id,"run_attempt":attempt,
               "phase":phase,"container_name":container,"container_id":None,
               "container_retained":False,"prior_attempt":previous.get("source_revision") if previous else None,
               "bootstrap_revision":BOOTSTRAP,"bootstrap_run":BOOTSTRAP_RUN,
               "last_good_before":load(lastgood),"stages":[],"diagnostics":[],
               "evidence_class":"NONE","status":"STARTED"}
    code = 30
    entered_container = False
    def timed(label,args,lean=False):
        logfile = out/(label+".log")
        t = time.monotonic()
        with logfile.open("w") as f:
            p = subprocess.run([str(a) for a in args],stdout=f,stderr=subprocess.STDOUT)
        receipt["stages"].append({"stage":label,"seconds":round(time.monotonic()-t,3),
                                  "exit_code":p.returncode,"log":logfile.name})
        print("WARMBASE_STAGE",label,"exit",p.returncode,"seconds",receipt["stages"][-1]["seconds"],flush=True)
        if p.returncode:
            ds=diagnostics(logfile)
            receipt["diagnostics"]=ds
            if lean:
                kind, proto=classify(ds)
                raise Blocked(kind,"External Lean command failed at "+label,p.returncode,proto)
            raise Blocked("INFRASTRUCTURE_FAILURE","External command failed at "+label,p.returncode)
        return logfile
    def dexec(label,argv,lean=False):
        return timed(label,["docker","exec","-w","/workspace",container,
                     "flock","-n","-E","75","/workspace/.lake/warmbase-exec.lock",*argv],lean)
    try:
        if git("rev-parse","HEAD",cwd=checkout).stdout.strip()!=sha:
            raise Blocked("SOURCE_REVISION_MISMATCH","Checkout is not exact GitHub SHA",code=31)
        if not ancestor(BOOTSTRAP,sha,checkout):
            raise Blocked("SOURCE_REVISION_MISMATCH","Target not descended from audited bootstrap",code=31)
        if not shutil.which("docker"):
            raise Blocked("DOCKER_UNAVAILABLE","Docker executable unavailable; no host Lean fallback")
        timed("docker-capability",["docker","info","--format","{{.ServerVersion}}"])
        ident = load(state/"IDENTITY.json")
        inspect = run(["docker","inspect","--type","container",container],check=False)
        exists = inspect.returncode==0
        if ident and not exists:
            raise Blocked("CONTAINER_LOST","Registered container missing; explicit operator recovery required")
        if exists and not ident:
            raise Blocked("CONTAINER_IDENTITY_MISMATCH","Unregistered existing container; refusing adoption")
        key = run(["bash",checkout/"ops/verifier-cache-key.sh"],cwd=checkout).stdout.strip()
        if key != SEED_KEY:
            raise Blocked("DEPENDENCY_PIN_FAILURE","Toolchain/build configuration changed; new audited base required")
        toolpath=Path.home()/".elan/toolchains/leanprover--lean4---v4.33.1"
        if not (toolpath/"bin/lean").is_file() or not (toolpath/"bin/lake").is_file():
            raise Blocked("TOOLCHAIN_UNAVAILABLE","Pinned existing Lean 4.33.1 toolchain not present; no fallback")
        if ident:
            obj=json.loads(inspect.stdout)[0]
            receipt["container_id"]=obj["Id"]
            if (obj["Id"]!=ident["container_id"] or obj["Image"]!=ident["image_id"]
                or obj["Config"]["Labels"].get("rh-spine.branch")!=BRANCH
                or obj["Config"]["Labels"].get("rh-spine.repository")!=REPO):
                raise Blocked("CONTAINER_IDENTITY_MISMATCH","Container identity differs from registered state")
            if not obj["State"]["Running"]:
                timed("restart-existing",["docker","start",container])
            receipt["container_retained"]=True
            # A cancelled CI transport may have left a compiler running.
            busy=run(["docker","exec",container,"flock","-n","-E","75",
                      "/workspace/.lake/warmbase-exec.lock","true"],check=False)
            if busy.returncode:
                raise Blocked("CONTAINER_BUSY","Previous transaction still running or lock unavailable",busy.returncode)
            if hash_file(work/"lake-manifest.json")!=ident["manifest_sha256"]:
                raise Blocked("DEPENDENCY_PIN_FAILURE","Persistent dependency manifest changed")
            assert_clean(work)
            old=git("rev-parse","HEAD",cwd=work).stdout.strip()
            git("fetch","--no-tags",str(checkout),sha,cwd=work)
            if not ancestor(old,sha,work):
                raise Blocked("SOURCE_REVISION_MISMATCH","Stale or divergent target; no rewind",code=31)
            git("checkout","--detach",sha,cwd=work)
            receipt["source_delta_base"]=old
            receipt["container_reused"]=True
        else:
            if work.exists():
                raise Blocked("INCOMPLETE_BOOTSTRAP","Partial bootstrap workspace retained; inspect before retry")
            if phase=="probe-recover":
                raise Blocked("CONTAINER_LOST","Recovery must reuse first job's container")
            cache=Path.home()/".cache/rh-spine-verifier"
            deps=cache/"deps"/key
            seed=cache/"project"/key/SEED_CHANNEL
            if not (deps/"READY").is_file() or not (seed/"LAST_GOOD_SOURCE_SHA").is_file():
                raise Blocked("AUDITED_SEED_UNAVAILABLE","Previous successful WARMBASE cache missing on this host")
            if (seed/"LAST_GOOD_SOURCE_SHA").read_text().strip()!=BOOTSTRAP:
                raise Blocked("AUDITED_SEED_UNAVAILABLE","Seed source revision does not equal historical PASS")
            if not (seed/"last-good").is_dir() or not (deps/"packages").is_dir():
                raise Blocked("AUDITED_SEED_UNAVAILABLE","Compiled source-matched seed directories unavailable")
            git("clone","--no-local","--no-checkout",str(checkout),str(work))
            git("remote","remove","origin",cwd=work)
            git("checkout","--detach",sha,cwd=work)
            # Isolated copies; previous branch and shared cache are never mounted writable.
            with open(str(deps)+".lock","a") as dlock, open(str(seed)+".lock","a") as slock:
                fcntl.flock(dlock,fcntl.LOCK_EX)
                fcntl.flock(slock,fcntl.LOCK_EX)
                if (seed/"LAST_GOOD_SOURCE_SHA").read_text().strip()!=BOOTSTRAP:
                    raise Blocked("AUDITED_SEED_UNAVAILABLE","Seed advanced while waiting for lock")
                t=time.monotonic()
                copy_tree(deps/"packages",work/".lake/packages")
                shutil.copy2(deps/"lake-manifest.json",work/"lake-manifest.json")
                copy_tree(seed/"last-good",work/".lake/build")
                receipt["stages"].append({"stage":"seed-copy","seconds":round(time.monotonic()-t,3),"exit_code":0})
            pins=check_sources(work,work/"lake-manifest.json")
            (work/".lake/warmbase-home").mkdir(exist_ok=True)
            imagefile=checkout/"ops/warmbase-container/Dockerfile"
            image="rh-spine-warmbase-runtime:"+hash_file(imagefile)[:24]
            if run(["docker","image","inspect",image],check=False).returncode:
                timed("build-runtime-image",["docker","build","--pull=false","-t",image,str(imagefile.parent)])
            image_id=run(["docker","image","inspect","--format","{{.Id}}",image]).stdout.strip()
            uidgid=f"{os.getuid()}:{os.getgid()}"
            timed("instantiate",["docker","run","-d","--init","--restart","unless-stopped",
                "--name",container,"--label","rh-spine.branch="+BRANCH,
                "--label","rh-spine.repository="+REPO,"--user",uidgid,
                "--network","none","--cap-drop","ALL","--security-opt","no-new-privileges",
                "--read-only","--tmpfs","/tmp:rw,nosuid,nodev,mode=1777",
                "--mount",f"type=bind,source={work},target=/workspace",
                "--mount",f"type=bind,source={toolpath},target=/opt/lean,readonly",
                "-e","HOME=/workspace/.lake/warmbase-home",
                "-e","PATH=/opt/lean/bin:/usr/local/bin:/usr/bin:/bin",image_id])
            cid=run(["docker","inspect","--format","{{.Id}}",container]).stdout.strip()
            ident={"container_id":cid,"image_id":image_id,"key":key,
                   "manifest_sha256":hash_file(work/"lake-manifest.json"),"dependency_pins":pins}
            atomic_json(state/"IDENTITY.json",ident)
            receipt["container_id"]=cid
            receipt["container_retained"]=True
            receipt["container_reused"]=False
        entered_container=True
        receipt["dependency_pins"]=check_sources(work,work/"lake-manifest.json")
        receipt["manifest_sha256"]=hash_file(work/"lake-manifest.json")
        receipt["image_id"]=ident["image_id"]
        expected=os.environ.get("WARMBASE_EXPECTED_CONTAINER","")
        if phase=="probe-recover":
            if not expected or receipt["container_id"]!=expected or not previous or (
                previous.get("status")!="EXPECTED_PROBE_FAILURE" or previous.get("source_revision")!=sha
                or previous.get("run_id")!=run_id or previous.get("run_attempt")!=attempt
                or previous.get("container_id")!=expected):
                raise Blocked("RECOVERY_STATE_MISMATCH","Previous exact failure receipt or container ID absent")
        # Native tranche always measured against independently audited ancestor, never last attempt.
        good=load(lastgood)
        base=good["source_revision"] if good else BOOTSTRAP
        if not ancestor(base,sha,work):
            raise Blocked("SOURCE_REVISION_MISMATCH","Last-Good is not an ancestor",code=31)
        basefile=state/"ADMISSION_BASE"
        basefile.write_text(base+"\n")
        gate=run(["python3",checkout/"ops/check-native-admission.py","--head",sha,
                  "--last-good-source-file",basefile,"--initial-base-file","",
                  "--out-json",out/"native-admission.json"],cwd=work,check=False)
        if gate.returncode:
            raise Blocked("NATIVE_ADMISSION_REJECTED",gate.stdout[-4000:],gate.returncode,20)
        admission=load(out/"native-admission.json")
        if not admission or admission.get("base")!=base or not admission.get("allowed"):
            raise Blocked("NATIVE_ADMISSION_REJECTED","Gate did not use audited base",code=20)
        receipt["native_admission"]=admission
        version=dexec("lean-version",["lean","--version"])
        if "version 4.33.1," not in version.read_text():
            raise Blocked("TOOLCHAIN_MISMATCH","Unexpected external Lean version")
        receipt["lean_version"]=version.read_text().strip()
        probe=work/".lake/warmbase-probe/RecoveryProbe.lean"
        if phase=="probe-recover":
            if not probe.is_file() or probe.read_text()!=FAIL_PROBE:
                raise Blocked("RECOVERY_STATE_MISMATCH","Failed probe file was not retained")
            probe.write_text(FIX_PROBE)
            dexec("probe-recovered",["lake","env","lean",".lake/warmbase-probe/RecoveryProbe.lean"],True)
            receipt["same_container_recovery"]=True
        dexec("incremental-build",["lake","build","Local_spine"],True)
        audit=dexec("exact-audit",["lake","env","lean","Cutouts/Warmbase/ExactAudit.lean"],True)
        match=re.search(r"'Local_spine\.conditional_local_spine_closure' depends on axioms:\s*\[([^\]]*)\]",
                        audit.read_text(),re.S)
        if not match or {x.strip() for x in match.group(1).split(",") if x.strip()}!=AXIOMS:
            raise Blocked("AXIOM_AUDIT_REJECTED","Missing or nonstandard transitive axiom receipt",code=16)
        receipt["axioms"]=sorted(AXIOMS)
        receipt["exact_type_audit"]=True
        assert_clean(work)
        if phase=="probe-fail":
            probe.parent.mkdir(parents=True,exist_ok=True)
            probe.write_text(FAIL_PROBE)
            try:
                dexec("probe-failure",["lake","env","lean",".lake/warmbase-probe/RecoveryProbe.lean"],True)
            except Blocked as e:
                if e.status!="TYPE_MISMATCH" or not any("RecoveryProbe.lean" in d.get("file","") for d in receipt["diagnostics"]):
                    raise
                receipt.update(status="EXPECTED_PROBE_FAILURE",protocol_code=e.code,
                               lean_exit_code=e.raw,evidence_class="INFRASTRUCTURE_TEST",
                               last_good_promoted=False)
                if os.environ.get("GITHUB_OUTPUT"):
                    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
                        f.write("recover=true\ncontainer_id="+receipt["container_id"]+"\n")
                code=0  # Expected negative test, NOT a mathematical pass.
            else:
                raise Blocked("NEGATIVE_TEST_FAILED","Deliberately invalid probe unexpectedly passed")
        else:
            snap=state/"snapshots"/(sha+"-"+run_id+"-"+attempt+"-"+phase)
            if snap.exists():
                raise Blocked("SNAPSHOT_COLLISION","Refusing to overwrite existing audited snapshot")
            copy_tree(work/".lake/build",snap)
            good={"source_revision":sha,"run_id":run_id,"run_attempt":attempt,
                  "snapshot":str(snap.relative_to(state)),"container_id":receipt["container_id"],
                  "evidence_class":"CONDITIONAL_LOCAL_SPINE","axioms":sorted(AXIOMS),
                  "manifest_sha256":receipt["manifest_sha256"]}
            atomic_json(lastgood,good)
            receipt.update(status="PASS",protocol_code=0,lean_exit_code=0,
                           evidence_class="CONDITIONAL_LOCAL_SPINE",last_good_promoted=True)
            code=0
    except Blocked as e:
        receipt.update(status=e.status,protocol_code=e.code,raw_exit_code=e.raw,
                       message=str(e),last_good_promoted=False)
        if e.code in {10,11,12,13,14,15,19}: receipt["lean_exit_code"]=e.raw
        code=e.code
    except Exception as e:
        receipt.update(status="INFRASTRUCTURE_FAILURE",protocol_code=30,
                       message=repr(e),last_good_promoted=False)
        code=30
    finally:
        # No docker rm, no build deletion, no dependency mutation by host cleanup.
        receipt["last_good_after"]=load(lastgood)
        receipt["elapsed_seconds"]=round(time.monotonic()-start,3)
        receipt["container_retained"]=bool(receipt["container_id"] and
            run(["docker","inspect","--format","{{.Id}}",container],check=False).returncode==0) if shutil.which("docker") else False
        if entered_container:
            atomic_json(state/"LAST_ATTEMPT.json",receipt)
        receipts=state/"receipts"
        receipts.mkdir(exist_ok=True)
        atomic_json(receipts/(run_id+"-"+attempt+"-"+phase+".json"),receipt)
        atomic_json(out/"warmbase-receipt.json",receipt)
        persistent_logs=state/"logs"/(run_id+"-"+attempt+"-"+phase)
        persistent_logs.mkdir(parents=True,exist_ok=True)
        for p in out.glob("*.log"): shutil.copy2(p,persistent_logs/p.name)
        print("WARMBASE_RECEIPT "+json.dumps(receipt,ensure_ascii=False),flush=True)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
                f.write("## WARMBASE v2 transaction\n\n- Status: "+receipt["status"]+
                        "\n- Phase: "+phase+"\n- Revision: "+sha+
                        "\n- Container: "+str(receipt["container_id"])+
                        "\n- Last-Good promoted: "+str(receipt.get("last_good_promoted",False))+
                        "\n- Full diagnostics: warmbase-receipt.json and stage logs.\n")
        lock.close()
    return code

if __name__=="__main__":
    sys.exit(main())
