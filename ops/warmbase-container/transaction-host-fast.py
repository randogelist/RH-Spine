#!/usr/bin/env python3
"""Fast persistent verifier on the authorized external Netcup runner.

This is an explicit host-instance benchmark because the runner account cannot
access the Docker socket. It preserves branch-owned source and build state, but
it is not represented as container-compliant evidence.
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
SCHEMA = "rh-spine-warmbase-host-fast-v1"


class Blocked(Exception):
    def __init__(self, status, message, raw=None, code=30):
        super().__init__(message)
        self.status = status
        self.raw = raw
        self.code = code


def run(args, cwd=None, check=True, env=None):
    process = subprocess.run(
        [str(a) for a in args],
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if check and process.returncode:
        raise Blocked(
            "INFRASTRUCTURE_FAILURE",
            f"{args[0]} failed: {process.stdout[-5000:]}",
            process.returncode,
        )
    return process


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check)


def ancestor(base, head, cwd):
    return git("merge-base", "--is-ancestor", base, head, cwd=cwd, check=False).returncode == 0


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def load(path):
    return json.loads(path.read_text()) if path.exists() else None


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_tree(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    run(["cp", "-a", "--reflink=auto", str(source) + "/.", str(destination) + "/"])


def diagnostics(log):
    if not log.exists():
        return []
    content = log.read_text(errors="replace")
    content = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", content)
    pattern = re.compile(
        r"(?m)^(?:(?:error|warning|info):\s*)?([^\n:]+\.lean):(\d+):(\d+)"
        r"(?:-(?:\d+:)?\d+)?:\s*(?:error:\s*)?(.*)"
    )
    matches = list(pattern.finditer(content))
    result = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
        message = (match.group(4) + "\n" + content[match.end():end]).strip()[:7000]
        if not re.search(
            r"\berror:|type mismatch|unsolved goals|unknown identifier|unknown constant|"
            r"unexpected token|tactic.*failed|heartbeat",
            match.group(0) + "\n" + message,
            re.I,
        ):
            continue
        result.append({
            "file": match.group(1).strip(),
            "line": int(match.group(2)),
            "column": int(match.group(3)),
            "message": message,
        })
    return result[:10] if result else ([{"message": content[-7000:]}] if content else [])


def classify(items):
    message = "\n".join(item.get("message", "") for item in items).lower()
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
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Unexpected non-git dependency")
        name = package["name"]
        revision = package["rev"]
        directory = packages / name
        if not directory.is_dir():
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Missing dependency: " + name)
        actual = git("rev-parse", "HEAD", cwd=directory).stdout.strip()
        if actual != revision:
            raise Blocked(
                "DEPENDENCY_PIN_FAILURE",
                f"Dependency mismatch: {name}: {actual} != {revision}",
            )
        pins[name] = revision
    if pins.get("tree") != TREE_PIN or pins.get("mathlib") != MATHLIB_PIN:
        raise Blocked("DEPENDENCY_PIN_FAILURE", "Tree or Mathlib pin mismatch")
    return pins


def assert_clean(work):
    dirty = git("status", "--porcelain", cwd=work).stdout.splitlines()
    unexpected = [line for line in dirty if line != "?? lake-manifest.json"]
    if unexpected:
        raise Blocked(
            "SOURCE_REVISION_MISMATCH",
            "Unexpected workspace changes: " + str(unexpected[:20]),
            code=31,
        )


def module_from_path(path):
    if path == "Local_spine.lean":
        return "Local_spine"
    if path.startswith("Local_spine/") and path.endswith(".lean"):
        return path[:-5].replace("/", ".")
    return None


def safe_label(value):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)[:100]


def main():
    mode = os.environ.get("WARMBASE_MODE", "promote")
    if mode not in {"fast", "promote"}:
        raise SystemExit("WARMBASE_MODE must be fast or promote")
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Linux":
        raise SystemExit("Authorized external Linux workflow only")
    if os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise SystemExit("Fast-amend pilot branch only")

    checkout = Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    source_sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    run_attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    branch_id = hashlib.sha256((REPO + "\n" + BRANCH).encode()).hexdigest()[:24]
    instance_id = "rh-spine-host-fast-" + branch_id
    root = Path.home() / ".cache/rh-spine-branch-instances" / "fast-v1" / branch_id
    work = root / "workspace"
    state = root / "state"
    output = checkout / "ci-results"
    output.mkdir(exist_ok=True)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.mkdir(exist_ok=True, mode=0o700)

    transaction_lock = open(root / "transaction.lock", "a")
    fcntl.flock(transaction_lock, fcntl.LOCK_EX)
    started = time.monotonic()
    last_good_path = state / "LAST_GOOD.json"
    previous = load(state / "LAST_ATTEMPT.json")
    receipt = {
        "schema": SCHEMA,
        "repository": REPO,
        "branch": BRANCH,
        "source_revision": source_sha,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "mode": mode,
        "instance_id": instance_id,
        "isolation_mode": "PERSISTENT_AUTHORIZED_EXTERNAL_HOST_INSTANCE",
        "container_compliant": False,
        "container_obstruction": "ghrunner lacks /var/run/docker.sock permission",
        "instance_reused": False,
        "prior_attempt": previous.get("source_revision") if previous else None,
        "bootstrap_revision": BOOTSTRAP,
        "bootstrap_run": BOOTSTRAP_RUN,
        "last_good_before": load(last_good_path),
        "stages": [],
        "diagnostics": [],
        "evidence_class": "NONE",
        "status": "STARTED",
    }
    entered_instance = False
    exit_code = 30
    external_env = os.environ.copy()
    external_env["PATH"] = str(Path.home() / ".elan" / "bin") + ":" + external_env.get("PATH", "")

    def timed(label, command, lean=False, cwd=None):
        log = output / (safe_label(label) + ".log")
        then = time.monotonic()
        with log.open("w") as handle:
            process = subprocess.run(
                [str(item) for item in command],
                cwd=cwd or work,
                env=external_env,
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
        print("WARMBASE_STAGE " + json.dumps(stage), flush=True)
        if process.returncode:
            receipt["diagnostics"] = diagnostics(log)
            if lean:
                status, protocol = classify(receipt["diagnostics"])
                raise Blocked(status, "External Lean failure at " + label, process.returncode, protocol)
            raise Blocked("INFRASTRUCTURE_FAILURE", "External command failure at " + label, process.returncode)
        return log

    try:
        if git("rev-parse", "HEAD", cwd=checkout).stdout.strip() != source_sha:
            raise Blocked("SOURCE_REVISION_MISMATCH", "Checkout is not exact source SHA", code=31)
        if not ancestor(BOOTSTRAP, source_sha, checkout):
            raise Blocked("SOURCE_REVISION_MISMATCH", "Source is not descended from bootstrap", code=31)

        key = run(["bash", checkout / "ops/verifier-cache-key.sh"], cwd=checkout).stdout.strip()
        if key != SEED_KEY:
            raise Blocked("DEPENDENCY_PIN_FAILURE", "Verifier cache key changed")
        cache = Path.home() / ".cache/rh-spine-verifier"
        dependencies = cache / "deps" / key
        packages = dependencies / "packages"
        manifest_source = dependencies / "lake-manifest.json"
        seed = cache / "project" / key / SEED_CHANNEL
        if not (dependencies / "READY").is_file() or not packages.is_dir() or not manifest_source.is_file():
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Shared dependency cache unavailable")
        if not (seed / "LAST_GOOD_SOURCE_SHA").is_file() or not (seed / "last-good").is_dir():
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Compiled source-matched seed unavailable")
        if (seed / "LAST_GOOD_SOURCE_SHA").read_text().strip() != BOOTSTRAP:
            raise Blocked("AUDITED_SEED_UNAVAILABLE", "Seed revision differs from historical PASS")

        identity_path = state / "IDENTITY.json"
        identity = load(identity_path)
        if identity:
            if (
                identity.get("schema") != SCHEMA
                or identity.get("instance_id") != instance_id
                or identity.get("dependency_root") != str(packages)
                or identity.get("manifest_sha256") != hash_file(work / "lake-manifest.json")
            ):
                raise Blocked("INSTANCE_IDENTITY_MISMATCH", "Persistent host-instance identity mismatch")
            package_link = work / ".lake" / "packages"
            if not package_link.is_symlink() or package_link.resolve() != packages.resolve():
                raise Blocked("DEPENDENCY_PIN_FAILURE", "Shared dependency link changed")
            assert_clean(work)
            old = git("rev-parse", "HEAD", cwd=work).stdout.strip()
            git("fetch", "--no-tags", str(checkout), source_sha, cwd=work)
            if not ancestor(old, source_sha, work):
                raise Blocked("SOURCE_REVISION_MISMATCH", "No rewind or divergent update allowed", code=31)
            git("checkout", "--detach", source_sha, cwd=work)
            receipt["source_delta_base"] = old
            receipt["instance_reused"] = True
        else:
            if work.exists():
                raise Blocked("INCOMPLETE_BOOTSTRAP", "Partial persistent workspace exists")
            with open(str(dependencies) + ".lock", "a") as dependency_lock, open(str(seed) + ".lock", "a") as seed_lock:
                fcntl.flock(dependency_lock, fcntl.LOCK_EX)
                fcntl.flock(seed_lock, fcntl.LOCK_EX)
                then = time.monotonic()
                git("clone", "--no-local", "--no-checkout", str(checkout), str(work))
                git("remote", "remove", "origin", cwd=work)
                git("checkout", "--detach", source_sha, cwd=work)
                lake_dir = work / ".lake"
                lake_dir.mkdir(exist_ok=True)
                os.symlink(packages, lake_dir / "packages", target_is_directory=True)
                shutil.copy2(manifest_source, work / "lake-manifest.json")
                copy_tree(seed / "last-good", lake_dir / "build")
                receipt["stages"].append({
                    "stage": "bootstrap-source-and-project-build",
                    "seconds": round(time.monotonic() - then, 3),
                    "exit_code": 0,
                })
            pins = dependency_pins(work / "lake-manifest.json", packages)
            identity = {
                "schema": SCHEMA,
                "instance_id": instance_id,
                "dependency_root": str(packages),
                "manifest_sha256": hash_file(work / "lake-manifest.json"),
                "dependency_pins": pins,
            }
            atomic_json(identity_path, identity)
            receipt["instance_reused"] = False

        entered_instance = True
        receipt["dependency_root"] = str(packages)
        receipt["dependency_reuse"] = "SHARED_SYMLINK_EXISTING_EXTERNAL_CACHE"
        receipt["manifest_sha256"] = hash_file(work / "lake-manifest.json")

        last_good = load(last_good_path)
        base = last_good["source_revision"] if last_good else BOOTSTRAP
        if not ancestor(base, source_sha, work):
            raise Blocked("SOURCE_REVISION_MISMATCH", "Last-Good is not an ancestor", code=31)

        admission_base = state / "ADMISSION_BASE"
        admission_base.write_text(base + "\n")
        gate = run(
            [
                "python3", checkout / "ops/check-native-admission.py",
                "--head", source_sha,
                "--last-good-source-file", admission_base,
                "--initial-base-file", "",
                "--out-json", output / "native-admission.json",
            ],
            cwd=work,
            check=False,
            env=external_env,
        )
        if gate.returncode:
            raise Blocked("NATIVE_ADMISSION_REJECTED", gate.stdout[-5000:], gate.returncode, 20)
        admission = load(output / "native-admission.json")
        if not admission or admission.get("base") != base or not admission.get("allowed"):
            raise Blocked("NATIVE_ADMISSION_REJECTED", "Admission gate did not use Last-Good", code=20)
        receipt["native_admission"] = admission

        changed_files = [
            line for line in git(
                "diff", "--name-only", base, source_sha, "--", "*.lean", cwd=work
            ).stdout.splitlines() if line
        ]
        changed_modules = []
        for path in changed_files:
            module = module_from_path(path)
            if module and module not in changed_modules:
                changed_modules.append(module)
        receipt["changed_lean_files"] = changed_files
        receipt["changed_modules"] = changed_modules

        version = timed("lean-version", ["lean", "--version"], cwd=work)
        if "version 4.33.1," not in version.read_text():
            raise Blocked("TOOLCHAIN_MISMATCH", "Unexpected external Lean version")
        receipt["lean_version"] = version.read_text().strip()

        for module in changed_modules:
            timed(
                "changed-module-" + safe_label(module),
                ["lake", "build", module],
                lean=True,
                cwd=work,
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
            exit_code = 0
        else:
            timed("integrated-local-spine-build", ["lake", "build", "Local_spine"], lean=True, cwd=work)
            audit = timed(
                "exact-type-and-axiom-audit",
                ["lake", "env", "lean", "Cutouts/Warmbase/ExactAudit.lean"],
                lean=True,
                cwd=work,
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
                raise Blocked("AXIOM_AUDIT_REJECTED", "Unexpected axioms: " + repr(actual_axioms), code=16)
            assert_clean(work)
            snapshot = state / "snapshots" / (source_sha + "-" + run_id + "-" + run_attempt)
            if snapshot.exists():
                raise Blocked("SNAPSHOT_COLLISION", "Refusing to overwrite Last-Good snapshot")
            then = time.monotonic()
            copy_tree(work / ".lake" / "build", snapshot)
            receipt["stages"].append({
                "stage": "promote-project-snapshot",
                "seconds": round(time.monotonic() - then, 3),
                "exit_code": 0,
            })
            promoted = {
                "source_revision": source_sha,
                "run_id": run_id,
                "run_attempt": run_attempt,
                "snapshot": str(snapshot.relative_to(state)),
                "instance_id": instance_id,
                "evidence_class": "CONDITIONAL_LOCAL_SPINE",
                "axioms": sorted(AXIOMS),
                "manifest_sha256": receipt["manifest_sha256"],
                "container_compliant": False,
            }
            atomic_json(last_good_path, promoted)
            receipt.update(
                status="PASS",
                protocol_code=0,
                lean_exit_code=0,
                exact_type_audit=True,
                axioms=sorted(AXIOMS),
                evidence_class="CONDITIONAL_LOCAL_SPINE",
                last_good_promoted=True,
            )
            exit_code = 0

    except Blocked as error:
        receipt.update(
            status=error.status,
            protocol_code=error.code,
            raw_exit_code=error.raw,
            message=str(error),
            last_good_promoted=False,
        )
        if error.code in {10, 11, 12, 13, 14, 15, 19}:
            receipt["lean_exit_code"] = error.raw
        exit_code = error.code
    except Exception as error:
        receipt.update(
            status="INFRASTRUCTURE_FAILURE",
            protocol_code=30,
            message=repr(error),
            last_good_promoted=False,
        )
        exit_code = 30
    finally:
        receipt["last_good_after"] = load(last_good_path)
        receipt["elapsed_seconds"] = round(time.monotonic() - started, 3)
        if entered_instance:
            atomic_json(state / "LAST_ATTEMPT.json", receipt)
        atomic_json(
            state / "receipts" / (run_id + "-" + run_attempt + "-" + mode + ".json"),
            receipt,
        )
        atomic_json(output / "warmbase-host-fast-receipt.json", receipt)
        persistent_logs = state / "logs" / (run_id + "-" + run_attempt + "-" + mode)
        persistent_logs.mkdir(parents=True, exist_ok=True)
        for log in output.glob("*.log"):
            shutil.copy2(log, persistent_logs / log.name)
        print("WARMBASE_RECEIPT " + json.dumps(receipt, ensure_ascii=False), flush=True)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a") as handle:
                handle.write(
                    "## WARMBASE fast external-host transaction\n\n"
                    f"- status: **{receipt['status']}**\n"
                    f"- mode: `{mode}`\n"
                    f"- source: `{source_sha}`\n"
                    f"- instance reused: `{receipt.get('instance_reused')}`\n"
                    f"- container compliant: `False`\n"
                    f"- changed modules: `{receipt.get('changed_modules', [])}`\n"
                    f"- elapsed seconds: `{receipt['elapsed_seconds']}`\n"
                    f"- Last-Good promoted: `{receipt.get('last_good_promoted', False)}`\n"
                )
        transaction_lock.close()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
