#!/usr/bin/env python3
"""Static SPINAL_COMPOSABLE_BINARY_V1 receipt/envelope check; never runs Lean.
Signing convention for this candidate: HMAC-SHA256 over raw receipt.json bytes,
hex digest in receipt.hmac. The trusted finalizer must agree before activation.
"""
import argparse
import hashlib
import hmac
import json
import pathlib
import re
import subprocess
import sys
import tarfile

HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
STANDARD = {"propext", "Classical.choice", "Quot.sound"}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest_stream(stream):
    h = hashlib.sha256()
    size = 0
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(block)
        size += len(block)
    return h.hexdigest(), size

def digest_file(path):
    with path.open("rb") as stream:
        return digest_stream(stream)

def safe_name(name):
    need(isinstance(name, str) and name and "\\" not in name, "invalid member name")
    p = pathlib.PurePosixPath(name)
    need(not p.is_absolute() and all(part not in ("", ".", "..") for part in name.split("/")), "unsafe member path")
    return p.as_posix()

def inventory(rows, binary=False):
    need(isinstance(rows, list) and bool(rows), "empty inventory")
    result = {}
    for row in rows:
        name = safe_name(row["path"])
        sha = row["sha256"]
        need(name not in result and HEX64.fullmatch(sha), "invalid or duplicate inventory entry")
        size = row.get("bytes")
        if binary:
            need(isinstance(size, int) and size >= 0, "invalid binary size")
            need(name.startswith("lib/lean/") and pathlib.PurePosixPath(name).suffix in (".olean", ".ilean"), "non-Lean binary member")
        result[name] = (sha, size)
    return result

def verify(receipt_path, signature_path, bundle, key, contract, source):
    raw = receipt_path.read_bytes()
    need(len(raw) <= 16 * 1024 * 1024, "oversized receipt")
    sig = signature_path.read_text(encoding="ascii").strip()
    need(len(key) >= 32 and HEX64.fullmatch(sig), "invalid signing key/signature")
    need(hmac.compare_digest(hmac.new(key, raw, hashlib.sha256).hexdigest(), sig), "receipt authentication failed")
    r = json.loads(raw)
    need(contract.get("schema") == "bridge-provider-envelope-contract-candidate-v1" and contract.get("enabled") is True, "release contract not enabled")
    need(r.get("schema") == "netcup-final-pass-receipt-v1" and r.get("result") == "PASS", "not a final-pass receipt")
    for field in ("receipt_id", "repository", "branch", "source_commit", "source_tree", "toolchain", "lake_manifest_sha256", "mathlib_revision", "target_module", "theorem", "exact_type", "source_endpoint", "destination_endpoint", "bundle_sha256", "bundle_bytes"):
        need(field in contract and r.get(field) == contract[field], "contract mismatch: " + field)
    for field in ("source_commit", "source_tree"):
        need(HEX40.fullmatch(r[field]), "invalid Git pin")
    for field in ("bundle_sha256", "lake_manifest_sha256"):
        need(HEX64.fullmatch(r[field]), "invalid hash")
    need(isinstance(r["bundle_bytes"], int) and 0 < r["bundle_bytes"] <= 2 * 1024**3, "bundle exceeds thin-release limit")
    need(isinstance(r.get("axioms"), list) and all(isinstance(x, str) for x in r["axioms"]) and set(r["axioms"]) <= STANDARD, "nonstandard or unknown axiom dependency")
    for field in ("source_endpoint", "destination_endpoint", "theorem", "exact_type", "target_module", "repository", "branch", "mathlib_revision", "toolchain"):
        need(isinstance(r[field], str) and r[field].strip(), "missing canonical field: " + field)
    def git(*args):
        return subprocess.run(["git", "-C", str(source), *args], check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120).stdout.strip()
    need(git("rev-parse", "--show-toplevel") == str(source.resolve()), "source root is not Git checkout root")
    need(git("rev-parse", "HEAD") == r["source_commit"], "checked-out Git commit mismatch")
    need(git("rev-parse", "HEAD^{tree}") == r["source_tree"], "checked-out Git tree mismatch")
    need(not git("status", "--porcelain", "--untracked-files=all"), "source checkout is dirty")
    need(contract.get("exact_adjacent_signature_reviewed") is True and contract.get("no_unresolved_premise_reviewed") is True, "bridge review gate missing")
    src = inventory(r["source_files"])
    binaries = inventory(r["binary_members"], binary=True)
    for name, (sha, _) in src.items():
        p = source / name
        need(p.is_file() and p.resolve().is_relative_to(source.resolve()) and not any(q.is_symlink() for q in [p, *p.parents] if q != source.parent), "missing or unsafe source: " + name)
        need(digest_file(p)[0] == sha, "source mismatch: " + name)
    need(digest_file(source / "lake-manifest.json")[0] == r["lake_manifest_sha256"], "manifest hash mismatch")
    need((source / "lean-toolchain").read_text().strip() == r["toolchain"], "toolchain mismatch")
    need(digest_file(bundle) == (r["bundle_sha256"], r["bundle_bytes"]), "unchanged bundle mismatch")
    need(any(x.endswith(".olean") for x in binaries) and any(x.endswith(".ilean") for x in binaries), "incomplete Lean binary inventory")
    # No extraction. Reject nonregular files, duplicate paths and unlisted binaries.
    seen = set()
    seen_regular = set()
    total = 0
    with tarfile.open(bundle, "r:gz") as archive:
        for member in archive:
            name = member.name.rstrip("/")
            if name in ("", ".") and member.isdir():
                continue
            if name.startswith("./"):
                name = name[2:]
            name = safe_name(name)
            need(name not in seen, "duplicate archive path")
            seen.add(name)
            if member.isdir():
                continue
            need(member.isfile(), "nonregular archive member: " + name)
            seen_regular.add(name)
            total += member.size
            need(total <= 4 * 1024**3, "archive expanded size limit")
            if name.startswith("lib/lean/"):
                need(name in binaries, "unregistered binary: " + name)
                stream = archive.extractfile(member)
                need(stream is not None, "missing member stream")
                with stream:
                    need(digest_stream(stream) == binaries[name], "binary member mismatch: " + name)
    need(set(binaries) <= seen_regular, "missing regular archive binary member")
    return {"status": "STATIC_ENVELOPE_PASS", "receipt_sha256": hashlib.sha256(raw).hexdigest(), "bundle_sha256": r["bundle_sha256"], "source_commit": r["source_commit"], "theorem": r["theorem"], "classification_ceiling": "STATIC_RECEIPT_VERIFICATION_ONLY", "lean_execution": "NONE"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("receipt", "hmac", "bundle", "key-file", "contract", "source-root"):
        p.add_argument("--" + arg, required=True, type=pathlib.Path)
    a = p.parse_args()
    result = verify(a.receipt, a.hmac, a.bundle, a.key_file.read_bytes(), json.loads(a.contract.read_text()), a.source_root)
    print(json.dumps(result, sort_keys=True, indent=2))

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.SubprocessError) as e:
        print("STATIC_ENVELOPE_BLOCKED:", type(e).__name__, str(e), file=sys.stderr)
        sys.exit(1)
