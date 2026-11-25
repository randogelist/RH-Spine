#!/usr/bin/env python3
"""Static verifier for BRIDGE_BRICK_PROTOCOL_v1.

This program verifies hashes, manifest relationships, release metadata and
proof-status naming. It never invokes Lean, Lake, Git, Docker, or the network.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
from typing import Any

SHA1 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SHA256_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
SPINE = re.compile(r"^Spine_[0-9]{4}$")
BRIDGE = re.compile(r"^BR[0-9]{6}$")

REQUIRED_ROLES = {
    "LEAN_TOOLCHAIN",
    "LAKE_MANIFEST",
    "OLEAN",
    "ILEAN",
    "THEOREM_TYPE",
    "THEOREM_PRINT",
    "AXIOM_REPORT",
    "IMPORT_CLOSURE",
    "COMPILER_LOG",
    "FINAL_RECEIPT",
    "FINAL_RECEIPT_HMAC",
}

REQUIRED_NON_IMPLICATIONS = {
    "NETCUP_FINAL_PASS != CI_RECEIPT_PASS",
    "CI_RECEIPT_PASS != MIRRORED",
    "UNCONDITIONAL_LEAN_PROOF != PREMISE_FREE_STATEMENT",
}

ROLE_TO_FINAL_FIELD = {
    "LAKE_MANIFEST": ("toolchain", "lake_manifest_sha256"),
    "COMPILER_LOG": ("final_pass", "compiler_log_sha256"),
    "THEOREM_TYPE": ("final_pass", "theorem_type_sha256"),
    "THEOREM_PRINT": ("final_pass", "theorem_print_sha256"),
    "AXIOM_REPORT": ("final_pass", "axiom_report_sha256"),
    "IMPORT_CLOSURE": ("final_pass", "import_closure_sha256"),
    "FINAL_RECEIPT": ("final_pass", "receipt_sha256"),
    "FINAL_RECEIPT_HMAC": ("final_pass", "receipt_hmac_sha256"),
}


class VerificationError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


def load_object(path: pathlib.Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"JSON object required: {path}")
    return value


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_member(root: pathlib.Path, relative: str) -> pathlib.Path:
    pure = pathlib.PurePosixPath(relative)
    require(not pure.is_absolute(), f"absolute inventory path: {relative}")
    require(bool(pure.parts), f"empty inventory path: {relative}")
    require(all(part not in {"", ".", ".."} for part in pure.parts),
            f"unsafe inventory path: {relative}")
    candidate = root.joinpath(*pure.parts)
    resolved_root = root.resolve(strict=True)
    resolved = candidate.resolve(strict=True)
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise VerificationError(f"inventory path escapes root: {relative}") from exc
    require(not candidate.is_symlink(), f"symlink forbidden in brick: {relative}")
    require(candidate.is_file(), f"inventory file missing: {relative}")
    return candidate


def canonical_inventory(entries: list[dict[str, Any]]) -> bytes:
    normalized = [
        {
            "path": item["path"],
            "role": item["role"],
            "size_bytes": item["size_bytes"],
            "sha256": item["sha256"],
        }
        for item in sorted(entries, key=lambda item: item["path"])
    ]
    return (json.dumps(normalized, sort_keys=True, separators=(",", ":")) + "\n").encode()


def expected_files_sha256(entries: list[dict[str, Any]]) -> str:
    return "".join(
        f"{item['sha256']}  {item['path']}\n"
        for item in sorted(entries, key=lambda item: item["path"])
    )


def single_role(entries: list[dict[str, Any]], role: str) -> dict[str, Any]:
    matches = [entry for entry in entries if entry["role"] == role]
    require(len(matches) == 1, f"expected exactly one {role}, found {len(matches)}")
    return matches[0]


def expected_tag_prefix(statement_status: str) -> str:
    mapping = {
        "PREMISE_FREE": "unconditional/",
        "EXPLICITLY_CONDITIONAL": "unconditional-proof/",
        "CONDITIONAL_ON_EXPLICIT_CERTIFICATES": "conditional-closed/",
    }
    require(statement_status in mapping, f"invalid statement status: {statement_status}")
    return mapping[statement_status]


def verify_manifest(manifest: dict[str, Any], root: pathlib.Path) -> dict[str, Any]:
    require(manifest.get("schema") == "lean-spine-bridge-brick-v1", "manifest schema mismatch")
    require(SPINE.fullmatch(str(manifest.get("spine_id", ""))) is not None, "invalid spine_id")
    require(BRIDGE.fullmatch(str(manifest.get("bridge_id", ""))) is not None, "invalid bridge_id")
    require(SHA256.fullmatch(str(manifest.get("brick_sha256", ""))) is not None,
            "invalid brick_sha256")

    source = manifest.get("source")
    require(isinstance(source, dict), "source object missing")
    require(SHA1.fullmatch(str(source.get("commit", ""))) is not None, "invalid source commit")
    require(source.get("clean_tree") is True, "source tree is not declared clean")

    toolchain = manifest.get("toolchain")
    require(isinstance(toolchain, dict), "toolchain object missing")
    require(SHA256.fullmatch(str(toolchain.get("lake_manifest_sha256", ""))) is not None,
            "invalid lake manifest hash")

    final_pass = manifest.get("final_pass")
    require(isinstance(final_pass, dict), "final_pass object missing")
    require(final_pass.get("classification") == "NETCUP_FINAL_PASS",
            "classification is not NETCUP_FINAL_PASS")
    require(final_pass.get("source_matched") is True, "final pass is not source matched")
    require(final_pass.get("network_disabled_after_materialization") is True,
            "network isolation was not recorded")

    status = manifest.get("status")
    require(isinstance(status, dict), "status object missing")
    require(status.get("proof_status") == "UNCONDITIONAL_LEAN_PROOF",
            "proof_status is not UNCONDITIONAL_LEAN_PROOF")
    require(status.get("evidence_status") in {"E3_AXIOM_AUDITED", "E4_PUBLISHED"},
            "invalid evidence_status")

    non_implications = manifest.get("non_implications")
    require(isinstance(non_implications, list), "non_implications must be a list")
    require(REQUIRED_NON_IMPLICATIONS.issubset(set(non_implications)),
            "required non-implications are missing")

    entries = manifest.get("inventory")
    require(isinstance(entries, list) and entries, "inventory must be non-empty")
    paths: set[str] = set()
    roles: set[str] = set()
    for entry in entries:
        require(isinstance(entry, dict), "inventory entry must be an object")
        relative = entry.get("path")
        role = entry.get("role")
        size = entry.get("size_bytes")
        digest = entry.get("sha256")
        require(isinstance(relative, str), "inventory path must be a string")
        require(relative not in paths, f"duplicate inventory path: {relative}")
        paths.add(relative)
        require(isinstance(role, str), f"inventory role missing for {relative}")
        roles.add(role)
        require(isinstance(size, int) and size >= 0, f"invalid size for {relative}")
        require(isinstance(digest, str) and SHA256.fullmatch(digest) is not None,
                f"invalid SHA-256 for {relative}")
        file_path = safe_member(root, relative)
        require(file_path.stat().st_size == size, f"size mismatch: {relative}")
        require(sha256_file(file_path) == digest, f"hash mismatch: {relative}")

    missing_roles = REQUIRED_ROLES - roles
    require(not missing_roles, f"required roles missing: {sorted(missing_roles)}")

    brick_sha = hashlib.sha256(canonical_inventory(entries)).hexdigest()
    require(brick_sha == manifest["brick_sha256"], "canonical brick digest mismatch")

    checksum_path = root / "files.sha256"
    require(checksum_path.is_file() and not checksum_path.is_symlink(),
            "files.sha256 missing or is a symlink")
    require(checksum_path.read_text(encoding="utf-8") == expected_files_sha256(entries),
            "files.sha256 does not match manifest inventory")

    for role, field_path in ROLE_TO_FINAL_FIELD.items():
        entry = single_role(entries, role)
        parent, field = field_path
        declared = manifest[parent][field]
        require(entry["sha256"] == declared,
                f"{role} hash does not match {parent}.{field}")

    oci = manifest.get("oci")
    require(isinstance(oci, dict), "oci object missing")
    require(SHA256_DIGEST.fullmatch(str(oci.get("image_digest", ""))) is not None,
            "invalid OCI image digest")
    require(SHA256_DIGEST.fullmatch(str(oci.get("base_image_digest", ""))) is not None,
            "invalid OCI base image digest")
    labels = oci.get("labels")
    require(isinstance(labels, dict), "OCI labels missing")
    expected_labels = {
        "org.randogelist.project": manifest["project_id"],
        "org.randogelist.spine": manifest["spine_id"],
        "org.randogelist.bridge": manifest["bridge_id"],
        "org.randogelist.left-node": manifest["edge"]["left_node"],
        "org.randogelist.right-node": manifest["edge"]["right_node"],
        "org.randogelist.source-commit": source["commit"],
        "org.randogelist.lean-toolchain": toolchain["lean_toolchain"],
        "org.randogelist.lake-manifest-sha256": toolchain["lake_manifest_sha256"],
        "org.randogelist.brick-sha256": f"sha256:{manifest['brick_sha256']}",
        "org.randogelist.netcup-final-receipt-sha256": final_pass["receipt_sha256"],
    }
    for key, value in expected_labels.items():
        require(labels.get(key) == value, f"OCI label mismatch: {key}")

    return {
        "brick_sha256": brick_sha,
        "inventory_count": len(entries),
        "source_commit": source["commit"],
        "statement_status": status["statement_status"],
        "evidence_status": status["evidence_status"],
    }


def verify_release(request: dict[str, Any], manifest: dict[str, Any]) -> None:
    require(request.get("schema") == "lean-spine-bridge-release-request-v1",
            "release request schema mismatch")
    require(request.get("status") == "READY_FOR_CI", "release request is not READY_FOR_CI")
    for key in ("project_id", "spine_id", "bridge_id"):
        require(request.get(key) == manifest.get(key), f"release request mismatch: {key}")
    require(request["source"]["commit"] == manifest["source"]["commit"],
            "release source commit mismatch")
    require(request["brick"]["sha256"] == manifest["brick_sha256"],
            "release brick digest mismatch")
    require(request["oci"]["image_digest"] == manifest["oci"]["image_digest"],
            "release OCI digest mismatch")
    require(request["final_receipt_sha256"] == manifest["final_pass"]["receipt_sha256"],
            "release final receipt mismatch")
    expected_status = request["expected_status"]
    require(expected_status["proof_status"] == manifest["status"]["proof_status"],
            "release proof status mismatch")
    require(expected_status["statement_status"] == manifest["status"]["statement_status"],
            "release statement status mismatch")
    prefix = expected_tag_prefix(manifest["status"]["statement_status"])
    require(str(request["requested_tag"]).startswith(prefix),
            f"requested tag must start with {prefix}")
    require(manifest["brick_sha256"].startswith(request["requested_tag"].split("/")[-1]),
            "requested tag digest suffix is not a brick digest prefix")


def verify_registry(registry: dict[str, Any], manifest: dict[str, Any],
                    request: dict[str, Any] | None) -> None:
    require(registry.get("schema") == "lean-spine-bridge-registry-entry-v1",
            "registry schema mismatch")
    for key in ("project_id", "spine_id", "bridge_id"):
        require(registry.get(key) == manifest.get(key), f"registry mismatch: {key}")
    require(registry["source_commit"] == manifest["source"]["commit"],
            "registry source commit mismatch")
    require(registry["brick"]["sha256"] == manifest["brick_sha256"],
            "registry brick digest mismatch")
    require(registry["oci"]["image_digest"] == manifest["oci"]["image_digest"],
            "registry OCI digest mismatch")
    require(registry["netcup_final_receipt_sha256"] ==
            manifest["final_pass"]["receipt_sha256"],
            "registry final receipt mismatch")
    require(registry["netcup_mirror"]["verified"] is True, "Netcup mirror not verified")
    require(registry["netcup_mirror"]["artifact_digest_matches"] is True,
            "GitHub artifact digest was not verified")
    require(registry["netcup_mirror"]["inner_bundle_sha256_matches"] is True,
            "inner bundle digest was not verified")
    require(registry["status"]["evidence_status"] == "E4_PUBLISHED",
            "registry is not E4_PUBLISHED")
    require(registry["status"]["registry_status"] == "ACTIVE_IMMUTABLE",
            "registry is not ACTIVE_IMMUTABLE")
    if request is not None:
        require(registry["proof_status_tag"] == request["requested_tag"],
                "registry tag does not match release request")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=pathlib.Path, required=True)
    parser.add_argument("--root", type=pathlib.Path, required=True)
    parser.add_argument("--release-request", type=pathlib.Path)
    parser.add_argument("--registry", type=pathlib.Path)
    parser.add_argument("--expected-source-commit")
    parser.add_argument("--receipt-out", type=pathlib.Path)
    args = parser.parse_args()

    try:
        root = args.root.resolve(strict=True)
        manifest = load_object(args.manifest)
        summary = verify_manifest(manifest, root)
        if args.expected_source_commit is not None:
            require(SHA1.fullmatch(args.expected_source_commit) is not None,
                    "invalid expected source commit")
            require(summary["source_commit"] == args.expected_source_commit,
                    "checked-out source commit mismatch")

        release = load_object(args.release_request) if args.release_request else None
        if release is not None:
            verify_release(release, manifest)

        registry = load_object(args.registry) if args.registry else None
        if registry is not None:
            verify_registry(registry, manifest, release)

        receipt = {
            "schema": "bridge-brick-static-verification-v1",
            "status": "PASS",
            "manifest": str(args.manifest),
            "root": str(root),
            "brick_sha256": summary["brick_sha256"],
            "inventory_count": summary["inventory_count"],
            "source_commit": summary["source_commit"],
            "statement_status": summary["statement_status"],
            "evidence_status": summary["evidence_status"],
            "release_request_verified": release is not None,
            "registry_verified": registry is not None,
            "lean_execution": "NONE",
            "docker_execution": "NONE",
            "network_access": "NONE",
        }
        text = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
        if args.receipt_out:
            args.receipt_out.parent.mkdir(parents=True, exist_ok=True)
            args.receipt_out.write_text(text, encoding="utf-8")
        sys.stdout.write(text)
        return 0
    except (OSError, ValueError, KeyError, TypeError, VerificationError) as exc:
        failure = {
            "schema": "bridge-brick-static-verification-v1",
            "status": "FAILED",
            "error": f"{type(exc).__name__}: {exc}",
            "lean_execution": "NONE",
            "docker_execution": "NONE",
            "network_access": "NONE",
        }
        sys.stderr.write(json.dumps(failure, indent=2, sort_keys=True) + "\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
