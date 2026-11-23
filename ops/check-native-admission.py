#!/usr/bin/env python3
import argparse
import difflib
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ZERO_SHA = "0" * 40
METRIC_BLOCK = re.compile(r"/\-[\s\S]*?\-/", re.MULTILINE)

def sh(*args):
    return subprocess.check_output(args, text=True).strip()

def exists_commit(sha):
    if not sha or sha == ZERO_SHA:
        return False
    try:
        subprocess.check_call(
            ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        return True
    except subprocess.CalledProcessError:
        return False

def normalize(text):
    def repl(m):
        block = m.group(0)
        return "" if "STRUCTURAL_METRIC_METADATA" in block else block
    return METRIC_BLOCK.sub(repl, text)

def git_text(rev, path):
    try:
        return subprocess.check_output(
            ["git", "show", f"{rev}:{path}"],
            text=True, stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError:
        return ""

def changed_paths(base, head):
    out = sh("git", "diff", "--name-status", "-M", base, head, "--", "*.lean")
    items = []
    if not out:
        return items
    for line in out.splitlines():
        cols = line.split("\t")
        status = cols[0]
        if status.startswith("R") or status.startswith("C"):
            items.append((status, cols[1], cols[2]))
        else:
            items.append((status, cols[1], cols[1]))
    return items

def math_path(path):
    return path.endswith(".lean") and not path.startswith("Cutouts/")

def count_delta(old_text, new_text):
    old = normalize(old_text).splitlines()
    new = normalize(new_text).splitlines()
    sm = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
    added = deleted = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert":
            added += j2 - j1
        elif tag == "delete":
            deleted += i2 - i1
        elif tag == "replace":
            deleted += i2 - i1
            added += j2 - j1
    return added, deleted

def cache_key(repo):
    schema = "rh-spine-verifier-cache-v1\n"
    data = schema
    data += (repo / "lean-toolchain").read_text(encoding="utf-8")
    data += (repo / "lakefile.toml").read_text(encoding="utf-8")
    return hashlib.sha256(data.encode()).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--head", default=os.environ.get("GITHUB_SHA", "HEAD"))
    ap.add_argument("--fallback-base", default="")
    ap.add_argument("--last-good-source-file", default=os.environ.get("NATIVE_LAST_GOOD_SOURCE_FILE", ""))
    ap.add_argument("--initial-base-file", default=os.environ.get("NATIVE_ADMISSION_INITIAL_BASE_FILE", "NATIVE_ADMISSION_BASE.txt"))
    ap.add_argument("--out-json", required=True)
    args = ap.parse_args()

    repo = Path.cwd().resolve()
    head = sh("git", "rev-parse", args.head)

    root = Path(os.environ.get(
        "RH_VERIFIER_CACHE_ROOT",
        str(Path.home() / ".cache" / "rh-spine-verifier")
    ))
    channel = os.environ.get("RH_VERIFIER_CHANNEL", os.environ.get("GITHUB_REF_NAME", "local"))
    safe_channel = re.sub(r"[^A-Za-z0-9._-]", "_", channel)
    base_dir = root / "project" / cache_key(repo) / safe_channel
    last_good_file = Path(args.last_good_source_file).expanduser() if args.last_good_source_file else (base_dir / "LAST_GOOD_SOURCE_SHA")

    base_source = "NONE"
    base = ""
    if last_good_file.exists():
        candidate = last_good_file.read_text(encoding="utf-8").strip()
        if exists_commit(candidate):
            base = candidate
            base_source = "EXPLICIT_LAST_GOOD" if args.last_good_source_file else "WARMBASE_LAST_GOOD"
    if not base and args.initial_base_file:
        initial_file = Path(args.initial_base_file).expanduser()
        if initial_file.exists():
            candidate = initial_file.read_text(encoding="utf-8").strip().splitlines()[0].strip()
            if exists_commit(candidate):
                base = candidate
                base_source = "PINNED_INITIAL_BASE"
    if not base and exists_commit(args.fallback_base):
        base = args.fallback_base
        base_source = "PUSH_BEFORE_FALLBACK"
    if not base:
        try:
            parent = sh("git", "rev-parse", f"{head}^")
            if exists_commit(parent):
                base = parent
                base_source = "PARENT_FALLBACK"
        except subprocess.CalledProcessError:
            pass

    if not base:
        result = {
            "policy_version": "1.0",
            "head": head,
            "base": None,
            "base_source": "UNAVAILABLE",
            "changed_native_lines": 0,
            "added_native_lines": 0,
            "deleted_native_lines": 0,
            "class": "AUDIT_ONLY_NO_BASE",
            "allowed": True,
            "files": []
        }
        Path(args.out_json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        return

    try:
        if sh("git", "merge-base", "--is-ancestor", base, head) != "":
            pass
    except subprocess.CalledProcessError:
        base = sh("git", "merge-base", base, head)
        base_source += "_MERGE_BASE"

    total_add = total_del = 0
    file_rows = []
    for status, old_path, new_path in changed_paths(base, head):
        old_math = math_path(old_path)
        new_math = math_path(new_path)
        if not old_math and not new_math:
            continue
        old_text = git_text(base, old_path) if old_math else ""
        new_text = git_text(head, new_path) if new_math else ""
        add, delete = count_delta(old_text, new_text)
        total_add += add
        total_del += delete
        file_rows.append({
            "status": status,
            "old_path": old_path,
            "new_path": new_path,
            "added": add,
            "deleted": delete,
            "changed": add + delete
        })

    changed = total_add + total_del
    if changed == 0:
        cls = "CUTOUT_ONLY_OR_NON_NATIVE"
    elif changed <= 25:
        cls = "MICRO_ADMISSION"
    elif changed <= 50:
        cls = "STANDARD_ADMISSION"
    elif changed <= 100:
        cls = "LARGE_ADMISSION"
    else:
        cls = "OVERSIZE_ADMISSION"

    result = {
        "policy_version": "1.0",
        "channel": channel,
        "head": head,
        "base": base,
        "base_source": base_source,
        "changed_native_lines": changed,
        "added_native_lines": total_add,
        "deleted_native_lines": total_del,
        "class": cls,
        "default_max": 50,
        "hard_max": 100,
        "allowed": changed <= 100,
        "files": file_rows
    }
    Path(args.out_json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## Native admission tranche\n\n")
            f.write(f"- class: **{cls}**\n")
            f.write(f"- changed native Lean lines: **{changed}**\n")
            f.write(f"- base: `{base}` ({base_source})\n")
            f.write(f"- head: `{head}`\n")

    if changed > 100:
        raise SystemExit(
            f"OVERSIZE_ADMISSION: {changed} changed native Lean lines > hard limit 100; split the tranche"
        )

if __name__ == "__main__":
    main()
