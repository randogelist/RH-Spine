#!/usr/bin/env python3
"""Fast persistent external verifier for the SOLOBOLO local-spine pilot.

No local Lean fallback. The GitHub branch owns one retained container and one
persistent writable workspace. Dependencies are shared read-only; only project
objects, source, receipts, and logs are branch-local.
"""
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
BRANCH = "ci/warmbase-v2-fast-amend-pilot"
REPO = "randogelist/RH-Spine"
TREE_PIN = "40e56bab026552e089d7afcfeff08d2defb9c005"
MATHLIB_PIN = "0df444a360eaa60ab8c11dca51a86af692955474"
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
SCHEMA = "rh-spine-warmbase-fast-v1"


class Blocked(Exception):
    def __init__(self, status, message, raw=None, code=30):
        super().__init__(message)
        self.status = status
        self.raw = raw
        self.code = code


def run(args, cwd=None, check=True):
    p = subprocess.run(
        [str(a) for a in args], cwd=cwd, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    if check and p.returncode:
        raise Blocked(
            "INFRASTRUCTURE_FAILURE",
            f"{args[0]} failed: {p.stdout[-5000:]}",
            p.returncode,
        )
    return p


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check)


def ancestor(a, b, cwd):
    return git("merge-base", "--is-ancestor", a, b, cwd=cwd, check=False).returncode == 0


def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def load(path):
    return json.loads(path.read_text()) if path.exists() else None


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_tree(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    run(["cp", "-a", "--reflink=auto", str(src) + "/.", str(dst) + "/"])


def diagnostics(log):
    if not log.exists():
        return []
    content = log.read_text(errors="replace")
    content = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", content)
    pattern = re.compile(
        r"(?m)^(?:(?:error|warning|info):\s*)?([^\n:]+\.lean):(\d+):(\d+)"
        r"(?:-(?:\d+:)?\d+)?:\s*(?:error:\s*)?(.*)"
    )
    found = list(pattern.finditer(content))
    result = []
    for i, match in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(content)
        text = (match.group(4) + "\n" + content[match.end():end]).strip()[:7000]
        if not re.search(
            r"\berror:|type mismatch|unsolved goals|unknown identifier|"
            r"unknown constant|unexpected token|tactic.*failed|heartbeat",
            match.group(0) + "\n" + text,
            re.I,
        ):
            continue
        result.append({
            "file": match.group(1).strip(),
            "line": int(match.group(2)),
            "column": int(match.group(3)),
            "message": text,
        })
    if not result and content:
        result = [{"message": content[-7000:]}]
    return result[:10]


def classify(ds):
    message = "\n".join(d.get("message", "") for d in ds).lower()
    if "type mismatch" in message or "application type mismatch" in message:
        return "TYPE_MISMATCH", 11
    if "unsolved goals" in message:
        return "UNSOLVED_GOALS", 12
    if "unknown identifier" in message or "unknown constant" in message:
        return "UNKNOWN_IDENTIFIER", 13
    if "unexpected token" in message or "syntax" in message:
        return "SYNTAX_ERROR", 10
    if "heartbeat" in message:
        return "HEARTBEAT_EXHAUSTION", 15
    if "tactic" in message and "failed" in message:
        return "TACTIC_FAILURE", 14
    return "LEAN_FAILURE", 19


def dependency_pins(manifest, packages):
    data = json.loads(manifest.read_text())
    pins = {}
    for package in data.get("packages", []):
        if package.get("type") != "git":
            raise Blocked(
                "DEPENDENCY_PIN_FAILURE",
                "Unexpected non-git package: " + str(package.get("name")),
            )
        name = package["name"]
        revision = package["rev"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in {".", ".."}:
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Invalid package name")
        directory = packages / name
        if not directory.is_dir():
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Missing dependency: " + name)
        actual = git("rev-parse", "HEAD", cwd=directory).stdout.strip()
        if actual != revision:
            raise Blocked(
                "DEPENDENCY_PIN_FAILURE",
                f"Dependency revision mismatch: {name}: {actual} != {revision}",
            )
        pins[name] = revision
    if pins.get("tree") != TREE_PIN or pins.get("mathlib") != MATHLIB_PIN:
        raise Blocked("DEPENDENCY_PIN_FAILURE", "Tree or Mathlib pin mismatch")
    return pins


def assert_clean(work):
    dirty = git("status", "--porcelain", cwd=work).stdout.splitlines()
    allowed = {"?? lake-manifest.json"}
    unexpected = [line for line in dirty if line not in allowed]
    if unexpected:
        raise Blocked(
            "SOURCE_REVISION_MISMATCH",
            "Unexpected working-tree changes: " + str(unexpected[:20]),
            code=31,
        )


def module_from_path(path):
    if not path.endswith(".lean") or path.startswith("Cutouts/"):
        return None
    if path == "Local_spine.lean":
        return "Local_spine"
    if path.startswith("Local_spine/"):
        return path[:-5].replace("/", ".")
    return None


def safe_label(text):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text)[:100]


def main():
    mode = os.environ.get("WARMBASE_MODE", "promote")
    if mode not in {"fast", "promote"}:
        raise SystemExit("WARMBASE_MODE must be fast or promote")
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Linux":
        raise SystemExit("Authorized external Linux workflow only")
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise SystemExit("Fast-amend pilot branch only")

    checkout = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    branch_id = hashlib.sha256((REPO + "\n" + BRANCH).encode()).hexdigest()[:24]
    container = "rh-spine-fast-" + branch_id
    root = Path.home() / ".cache/rh-spine-branch-containers" / "fast-v1" / branch_id
    work = root / "workspace"
    state = root / "state"
    out = checkout / "ci-results"
    out.mkdir(exist_ok=True)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.mkdir(exist_ok=True, mode=0o700)

    lock = open(root / "transaction.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    start = time.monotonic()
    last_good = state / "LAST_GOOD.json"
    previous = load(state / "LAST_ATTEMPT.json")
    receipt = {
        "schema": SCHEMA,
        "repository": REPO,
        "branch": BRANCH,
        "source_revision": sha,
        "run_id": run_id,
        "run_attempt": attempt,
        "mode": mode,
        "container_name": container,
        "container_id": None,
        "container_reused": False,
        "container_retained": False,
        "prior_attempt": previous.get("source_revision") if previous else None,
        "bootstrap_revision": BOOTSTRAP,
        "bootstrap_run": BOOTSTRAP_RUN,
        "last_good_before": load(last_good),
        "stages": [],
        "diagnostics": [],
        "evidence_class": "NONE",
        "status": "STARTED",
    }
    entered_container = False
    code = 30

    def timed(label, args, lean=False):
        log = out / (safe_label(label) + ".log")
        then = time.monotonic()
        with log.open("w") as handle:
            process = subprocess.run(
                [str(a) for a in args],
                stdout=handle,
                stderr=subprocess.STDOUT,
            )
        stage = {
            "stage": label,
            "seconds": round(time.monotonic() - then, 3),
            "exit_code": process.returncode,
            "log": log.name,
        }
        receipt["stages"].append(stage)
        print(
            "WARMBASE_STAGE " + json.dumps(stage, ensure_ascii=False),
            flush=True,
        )
        if process.returncode:
            receipt["diagnostics"] = diagnostics(log)
            if lean:
                status, protocol = classify(receipt["diagnostics"])
                raise Blocked(status, "External Lean failure at " + label, process.returncode, protocol)
            raise Blocked(
                "INFRASTRUCTURE_FAILURE",
                "External command failure at " + label,
                process.returncode,
            )
        return log

    def dexec(label, args, lean=False):
        return timed(
            label,
            [
                "docker", "exec", "-w", "/workspace", container,
                "flock", "-n", "-E", "75",
                "/workspace/.lake/warmbase-exec.lock",
                *args,
            ],
            lean,
        )

    try:
        if git("rev-parse", "HEAD", cwd=checkout).stdout.strip() != sha:
            raise Blocked("SOURCE_REVISION_MISMATCH", "Checkout is not exact GitHub SHA", code=31)
        if not ancestor(BOOTSTRAP, sha, checkout):
            raise Blocked("SOURCE_REVISION_MISMATCH", "Target is not descended from bootstrap", code=31)
        if not shutil.which("docker"):
            raise Blocked("DOCKER_UNAVAILABLE", "Docker unavailable; no host Lean fallback")

        timed("docker-capability", ["docker", "info", "--format", "{{.ServerVersion}}"])
        key = run(["bash", checkout / "ops/verifier-cache-key.sh"], cwd=checkout).stdout.strip()
        if key != SEED_KEY:
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Verifier cache key changed")

        cache = Path.home() / ".cache/rh-spine-verifier"
        deps = cache / "deps" / key
        packages = deps / "packages"
        seed = cache / "project" / key / SEED_CHANNEL
        manifest_source = deps / "lake-manifest.json"
        if not (deps / "READY").is_file() or not packages.is_dir() or not manifest_source.is_file():
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Shared dependency cache unavailable")
        if not (seed / "LAST_GOOD_SOURCE_SHA").is_file() or not (seed / "last-good").is_dir():
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Compiled project seed unavailable")
        if (seed / "LAST_GOOD_SOURCE_SHA").read_text().strip() != BOOTSTRAP:
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Seed does not match historical PASS")

        toolpath = Path.home() / ".elan/toolchains/leanprover--lean4---v4.33.1"
        if not (toolpath / "bin/lean").is_file() or not (toolpath / "bin/lake").is_file():
            raise Blocked("TOOLCHAIN_UNAVAILABLE", "Pinned Lean 4.33.1 toolchain unavailable")

        identity_path = state / "IDENTITY.json"
        identity = load(identity_path)
        inspect = run(["docker", "inspect", "--type", "container", container], check=False)
        exists = inspect.returncode == 0

        if identity and not exists:
            raise Blocked("CONTAINER_LOST", "Registered branch container is missing")
        if exists and not identity:
            raise Blocked("CONTAINER_IDENTITY_MISMATCH", "Unregistered existing container")

        if identity:
            obj = json.loads(inspect.stdout)[0]
            receipt["container_id"] = obj["Id"]
            labels = obj["Config"]["Labels"]
            if (
                obj["Id"] != identity["container_id"]
                or obj["Image"] != identity["image_id"]
                or labels.get("rh-spine.branch") != BRANCH
                or labels.get("rh-spine.repository") != REPO
                or labels.get("rh-spine.schema") != SCHEMA
            ):
                raise Blocked("CONTAINER_IDENTITY_MISMATCH", "Container identity mismatch")
            if not obj["State"]["Running"]:
                timed("restart-existing-container", ["docker", "start", container])
            if hash_file(work / "lake-manifest.json") != identity["manifest_sha256"]:
                raise Blocked("DEPENDENCY_PIN_FAILURE", "Persistent manifest changed")
            if str(packages) != identity["dependency_root"]:
                raise Blocked("DEPENDENCY_PIN_FAILURE", "Dependency mount changed")
            busy = run(
                [
                    "docker", "exec", container,
                    "flock", "-n", "-E", "75",
                    "/workspace/.lake/warmbase-exec.lock", "true",
                ],
                check=False,
            )
            if busy.returncode:
                raise Blocked("CONTAINER_BUSY", "Previous transaction is still active", busy.returncode)
            assert_clean(work)
            old = git("rev-parse", "HEAD", cwd=work).stdout.strip()
            git("fetch", "--no-tags", str(checkout), sha, cwd=work)
            if not ancestor(old, sha, work):
                raise Blocked("SOURCE_REVISION_MISMATCH", "No rewind or divergent update allowed", code=31)
            git("checkout", "--detach", sha, cwd=work)
            receipt["source_delta_base"] = old
            receipt["container_reused"] = True
        else:
            if work.exists():
                raise Blocked("INCOMPLETE_BOOTSTRAP", "Partial workspace exists without identity")
            with open(str(deps) + ".lock", "a") as dep_lock, open(str(seed) + ".lock", "a") as seed_lock:
                fcntl.flock(dep_lock, fcntl.LOCK_EX)
                fcntl.flock(seed_lock, fcntl.LOCK_EX)
                then = time.monotonic()
                git("clone", "--no-local", "--no-checkout", str(checkout), str(work))
                git("remote", "remove", "origin", cwd=work)
                git("checkout", "--detach", sha, cwd=work)
                (work / ".lake" / "packages").mkdir(parents=True, exist_ok=True)
                shutil.copy2(manifest_source, work / "lake-manifest.json")
                copy_tree(seed / "last-good", work / ".lake" / "build")
                receipt["stages"].append({
                    "stage": "bootstrap-source-and-project-build",
                    "seconds": round(time.monotonic() - then, 3),
                    "exit_code": 0,
                })

            pins = dependency_pins(work / "lake-manifest.json", packages)
            (work / ".lake" / "warmbase-home").mkdir(exist_ok=True)
            imagefile = checkout / "ops/warmbase-container/Dockerfile"
            image = "rh-spine-warmbase-runtime:" + hash_file(imagefile)[:24]
            if run(["docker", "image", "inspect", image], check=False).returncode:
                timed(
                    "build-runtime-image",
                    ["docker", "build", "--pull=false", "-t", image, str(imagefile.parent)],
                )
            image_id = run(
                ["docker", "image", "inspect", "--format", "{{.Id}}", image]
            ).stdout.strip()
            uidgid = f"{os.getuid()}:{os.getgid()}"
            timed(
                "instantiate-branch-container",
                [
                    "docker", "run", "-d", "--init", "--restart", "unless-stopped",
                    "--name", container,
                    "--label", "rh-spine.branch=" + BRANCH,
                    "--label", "rh-spine.repository=" + REPO,
                    "--label", "rh-spine.schema=" + SCHEMA,
                    "--user", uidgid,
                    "--network", "none",
                    "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges",
                    "--read-only",
                    "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777",
                    "--mount", f"type=bind,source={work},target=/workspace",
                    "--mount", f"type=bind,source={packages},target=/workspace/.lake/packages,readonly",
                    "--mount", f"type=bind,source={toolpath},target=/opt/lean,readonly",
                    "-e", "HOME=/workspace/.lake/warmbase-home",
                    "-e", "PATH=/opt/lean/bin:/usr/local/bin:/usr/bin:/bin",
                    image_id,
                ],
            )
            container_id = run(
                ["docker", "inspect", "--format", "{{.Id}}", container]
            ).stdout.strip()
            identity = {
                "schema": SCHEMA,
                "container_id": container_id,
                "image_id": image_id,
                "key": key,
                "manifest_sha256": hash_file(work / "lake-manifest.json"),
                "dependency_root": str(packages),
                "dependency_pins": pins,
            }
            atomic_json(identity_path, identity)
            receipt["container_id"] = container_id
            receipt["container_reused"] = False

        entered_container = True
        receipt["container_retained"] = True
        receipt["manifest_sha256"] = hash_file(work / "lake-manifest.json")
        receipt["image_id"] = identity["image_id"]
        receipt["dependency_root"] = str(packages)
        receipt["dependency_reuse"] = "READ_ONLY_SHARED_MOUNT"

        good = load(last_good)
        base = good["source_revision"] if good else BOOTSTRAP
        if not ancestor(base, sha, work):
            raise Blocked("SOURCE_REVISION_MISMATCH", "Last-Good is not an ancestor", code=31)

        basefile = state / "ADMISSION_BASE"
        basefile.write_text(base + "\n")
        gate = run(
            [
                "python3", checkout / "ops/check-native-admission.py",
                "--head", sha,
                "--last-good-source-file", basefile,
                "--initial-base-file", "",
                "--out-json", out / "native-admission.json",
            ],
            cwd=work,
            check=False,
        )
        if gate.returncode:
            raise Blocked("NATIVE_ADMISSION_REJECTED", gate.stdout[-5000:], gate.returncode, 20)
        admission = load(out / "native-admission.json")
        if not admission or admission.get("base") != base or not admission.get("allowed"):
            raise Blocked("NATIVE_ADMISSION_REJECTED", "Admission gate did not use Last-Good", code=20)
        receipt["native_admission"] = admission

        changed = [
            line for line in git(
                "diff", "--name-only", base, sha, "--", "*.lean", cwd=work
            ).stdout.splitlines() if line
        ]
        modules = []
        for path in changed:
            module = module_from_path(path)
            if module and module not in modules:
                modules.append(module)
        receipt["changed_lean_files"] = changed
        receipt["changed_modules"] = modules

        version = dexec("lean-version", ["lean", "--version"])
        if "version 4.33.1," not in version.read_text():
            raise Blocked("TOOLCHAIN_MISMATCH", "Unexpected Lean version")
        receipt["lean_version"] = version.read_text().strip()

        for module in modules:
            dexec(
                "changed-module-" + safe_label(module),
                ["lake", "build", module],
                True,
            )

        if mode == "fast":
            assert_clean(work)
            receipt.update(
                status="FAST_PASS",
                protocol_code=0,
                lean_exit_code=0,
                evidence_class="PREPARED_CHANGED_MODULES",
                last_good_promoted=False,
            )
            code = 0
        else:
            dexec("integrated-local-spine-build", ["lake", "build", "Local_spine"], True)
            audit = dexec(
                "exact-type-and-axiom-audit",
                ["lake", "env", "lean", "Cutouts/Warmbase/ExactAudit.lean"],
                True,
            )
            match = re.search(
                r"'Local_spine\.conditional_local_spine_closure' depends on axioms:\s*\[([^\]]*)\]",
                audit.read_text(),
                re.S,
            )
            actual_axioms = {
                item.strip() for item in match.group(1).split(",") if item.strip()
            } if match else None
            if actual_axioms != AXIOMS:
                raise Blocked(
                    "AXIOM_AUDIT_REJECTED",
                    "Unexpected transitive axioms: " + repr(actual_axioms),
                    code=16,
                )
            assert_clean(work)
            snapshot = state / "snapshots" / (sha + "-" + run_id + "-" + attempt)
            if snapshot.exists():
                raise Blocked("SNAPSHOT_COLLISION", "Refusing to overwrite snapshot")
            then = time.monotonic()
            copy_tree(work / ".lake" / "build", snapshot)
            receipt["stages"].append({
                "stage": "promote-project-snapshot",
                "seconds": round(time.monotonic() - then, 3),
                "exit_code": 0,
            })
            promoted = {
                "source_revision": sha,
                "run_id": run_id,
                "run_attempt": attempt,
                "snapshot": str(snapshot.relative_to(state)),
                "container_id": receipt["container_id"],
                "evidence_class": "CONDITIONAL_LOCAL_SPINE",
                "axioms": sorted(AXIOMS),
                "manifest_sha256": receipt["manifest_sha256"],
            }
            atomic_json(last_good, promoted)
            receipt.update(
                status="PASS",
                protocol_code=0,
                lean_exit_code=0,
                exact_type_audit=True,
                axioms=sorted(AXIOMS),
                evidence_class="CONDITIONAL_LOCAL_SPINE",
                last_good_promoted=True,
            )
            code = 0

    except Blocked as exc:
        receipt.update(
            status=exc.status,
            protocol_code=exc.code,
            raw_exit_code=exc.raw,
            message=str(exc),
            last_good_promoted=False,
        )
        if exc.code in {10, 11, 12, 13, 14, 15, 19}:
            receipt["lean_exit_code"] = exc.raw
        code = exc.code
    except Exception as exc:
        receipt.update(
            status="INFRASTRUCTURE_FAILURE",
            protocol_code=30,
            message=repr(exc),
            last_good_promoted=False,
        )
        code = 30
    finally:
        receipt["last_good_after"] = load(last_good)
        receipt["elapsed_seconds"] = round(time.monotonic() - start, 3)
        if receipt.get("container_id") and shutil.which("docker"):
            retained = run(
                ["docker", "inspect", "--format", "{{.Id}}", container],
                check=False,
            ).returncode == 0
            receipt["container_retained"] = retained
        if entered_container:
            atomic_json(state / "LAST_ATTEMPT.json", receipt)
        atomic_json(
            state / "receipts" / (run_id + "-" + attempt + "-" + mode + ".json"),
            receipt,
        )
        atomic_json(out / "warmbase-fast-receipt.json", receipt)
        persistent_logs = state / "logs" / (run_id + "-" + attempt + "-" + mode)
        persistent_logs.mkdir(parents=True, exist_ok=True)
        for path in out.glob("*.log"):
            shutil.copy2(path, persistent_logs / path.name)
        print("WARMBASE_RECEIPT " + json.dumps(receipt, ensure_ascii=False), flush=True)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a") as handle:
                handle.write(
                    "## WARMBASE fast-amend transaction\n\n"
                    f"- status: **{receipt['status']}**\n"
                    f"- mode: `{mode}`\n"
                    f"- source: `{sha}`\n"
                    f"- container reused: `{receipt.get('container_reused')}`\n"
                    f"- dependency reuse: `{receipt.get('dependency_reuse')}`\n"
                    f"- changed modules: `{receipt.get('changed_modules', [])}`\n"
                    f"- elapsed seconds: `{receipt['elapsed_seconds']}`\n"
                    f"- Last-Good promoted: `{receipt.get('last_good_promoted', False)}`\n"
                )
        lock.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
