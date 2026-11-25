#!/usr/bin/env bash
set -euo pipefail

REQUEST_ID="${1:-${NETCUP_REQUEST_ID:-NSEB-ENDPOINTS-WORK-0001}}"
SERVICE_ROOT="${NETCUP_GPT_ROOT:-/home/ghrunner/netcup-gpt-endpoint}"
WORKBENCH_ROOT="${NETCUP_LEAN_WORKBENCH_ROOT:-/home/ghrunner/netcup-lean-workbench}"
GITHUB_UPLOAD_LIMIT_BYTES="${GITHUB_UPLOAD_LIMIT_BYTES:-1500000000}"
OUT_ROOT="${GITHUB_WORKSPACE:-$PWD}/ci-results/netcup-lean-package/$REQUEST_ID"
PACKAGE_SCHEMA_VERSION="v3"

case "$REQUEST_ID" in
  ''|*[!A-Za-z0-9._-]*) echo "invalid request id" >&2; exit 20 ;;
esac

project="$SERVICE_ROOT/work/$REQUEST_ID/project"
result_dir="$SERVICE_ROOT/results/$REQUEST_ID"
request_dir="$SERVICE_ROOT/requests/$REQUEST_ID"
result_json="$result_dir/result.json"
state_json="$request_dir/state.json"
combined_log="$result_dir/combined.log"
compiled_root="$project/.lake/build/lib/lean"

for required in "$project" "$result_json" "$state_json" "$combined_log" \
  "$project/lean-toolchain" "$project/lakefile.lean" "$project/lake-manifest.json" \
  "$compiled_root"; do
  [[ -e "$required" ]] || { echo "missing required path: $required" >&2; exit 21; }
done

python3 - "$result_json" "$state_json" <<'PY'
import json, sys
result = json.load(open(sys.argv[1]))
state = json.load(open(sys.argv[2]))
assert result["status"] == "PASS", result
assert result["classification"] == "NETCUP_WORK_PASS", result
assert state["status"] == "PASS", state
assert state["classification"] == "NETCUP_WORK_PASS", state
assert result["request_id"] == state["request_id"], (result, state)
print("SOURCE_WORK_PASS=PASS")
PY

lock_root="$WORKBENCH_ROOT/locks"
mkdir -p "$lock_root" "$WORKBENCH_ROOT/endpoints/$REQUEST_ID" "$OUT_ROOT"
exec 9>"$lock_root/freeze-$REQUEST_ID.lock"
flock 9

result_sha="$(sha256sum "$result_json" | awk '{print $1}')"
package_id="${REQUEST_ID}-${PACKAGE_SCHEMA_VERSION}-${result_sha:0:16}"
package_parent="$WORKBENCH_ROOT/endpoints/$REQUEST_ID"
package_root="$package_parent/$package_id"
bundle="$package_root/${package_id}.thin.tar.zst"
sha_file="$bundle.sha256"
manifest="$package_root/stage/manifest.json"

build_new_package() {
  local staging_root stage staging_bundle staging_sha staging_manifest
  staging_root="$(mktemp -d "$package_parent/.${package_id}.staging.XXXXXX")"
  stage="$staging_root/stage"
  staging_bundle="$staging_root/${package_id}.thin.tar.zst"
  staging_sha="$staging_bundle.sha256"
  staging_manifest="$stage/manifest.json"

  cleanup_stage() { rm -rf "$staging_root"; }
  trap cleanup_stage RETURN

  mkdir -p "$stage/source" "$stage/lib/lean" "$stage/audit"

  # Copy exact project source without mutable Lake build/package state.
  tar --exclude='./.lake' -C "$project" -cf - . | tar -C "$stage/source" -xf -

  # Preserve only this project's compiled import surface, not the full Mathlib cache.
  cp -a "$compiled_root/." "$stage/lib/lean/"
  cp -a "$result_json" "$stage/audit/result.json"
  cp -a "$state_json" "$stage/audit/state.json"
  cp -a "$combined_log" "$stage/audit/combined.log"
  [[ -f "$result_dir/lake-manifest.json" ]] && \
    cp -a "$result_dir/lake-manifest.json" "$stage/audit/lake-manifest.json"

  python3 - "$result_json" "$state_json" "$stage" "$staging_manifest" \
      "$package_id" "$result_sha" <<'PY'
import json, pathlib, sys
result_path, state_path, stage_path, manifest_path, package_id, result_sha = sys.argv[1:]
result = json.load(open(result_path))
state = json.load(open(state_path))
stage = pathlib.Path(stage_path)
compiled = sorted(
    p.relative_to(stage).as_posix()
    for p in (stage / "lib" / "lean").rglob("*")
    if p.is_file() and p.suffix in {".olean", ".ilean"}
)
manifest = {
    "schema": "netcup-lean-endpoint-package-v3",
    "package_id": package_id,
    "request_id": result["request_id"],
    "classification": "NETCUP_WORK_PASS_PACKAGE",
    "source_repository": result["source_repository"],
    "source_commit": result["source_commit"],
    "source_mode": result["source_mode"],
    "lean_toolchain": result["expected_toolchain"],
    "mathlib_commit": result["expected_mathlib_commit"],
    "lake_manifest_sha256": result["lake_manifest_sha256"],
    "combined_log_sha256": result["combined_log_sha256"],
    "result_json_sha256": result_sha,
    "request_hash": state["request_hash"],
    "compiled_modules": compiled,
    "package_kind": "THIN_ENDPOINT_IMPORT_SURFACE",
    "dependency_policy": "Exact-compatible Mathlib cache required separately.",
    "source_work_pass_completed_utc": result["completed_utc"],
    "reproducibility": {
        "archive_mtime": "UTC 1970-01-01",
        "archive_owner": 0,
        "archive_group": 0,
        "zstd_threads": 1,
        "checksum_sidecar_uses_bundle_basename": True,
        "package_id_is_immutable": True,
    },
    "non_implications": [
        "NETCUP_WORK_PASS_PACKAGE != NETCUP_FINAL_PASS",
        "NETCUP_WORK_PASS_PACKAGE != CI_PUBLISHED_BINARY",
        "NETCUP_WORK_PASS_PACKAGE != FROZEN_UNCONDITIONAL",
        "PREPARED_OR_COMPILED_INTERFACE != PROOF_OF_ITS_HYPOTHESIS",
    ],
}
pathlib.Path(manifest_path).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
PY

  (
    cd "$stage"
    find . -type f ! -name files.sha256 -print0 \
      | sort -z \
      | xargs -0 sha256sum > files.sha256
  )

  # Fixed metadata and one zstd thread make the endpoint bundle reproducible.
  tar --sort=name --mtime='UTC 1970-01-01' --owner=0 --group=0 --numeric-owner \
    -I 'zstd -T1 -19 --no-progress' -cf "$staging_bundle" -C "$stage" .

  # The sidecar records only the bundle basename, so the package remains valid
  # after its staging directory is atomically renamed to the immutable location.
  (
    cd "$staging_root"
    sha256sum "$(basename "$staging_bundle")" > "$(basename "$staging_sha")"
  )

  # Publish atomically. An existing package ID may never be overwritten.
  if [[ -e "$package_root" ]]; then
    echo "IMMUTABILITY_CONFLICT: package appeared during staging: $package_root" >&2
    return 31
  fi
  mv "$staging_root" "$package_root"
  trap - RETURN
}

if [[ -d "$package_root" ]]; then
  [[ -s "$bundle" && -s "$sha_file" && -s "$manifest" ]] || {
    echo "IMMUTABILITY_CONFLICT: incomplete existing package: $package_root" >&2
    exit 30
  }
  (
    cd "$package_root"
    sha256sum -c "$(basename "$sha_file")"
  )
  python3 - "$manifest" "$package_id" "$result_sha" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
assert manifest["schema"] == "netcup-lean-endpoint-package-v3", manifest
assert manifest["package_id"] == sys.argv[2], manifest
assert manifest["result_json_sha256"] == sys.argv[3], manifest
assert manifest["reproducibility"]["checksum_sidecar_uses_bundle_basename"] is True, manifest
assert manifest["reproducibility"]["package_id_is_immutable"] is True, manifest
PY
  package_action="REUSED_IMMUTABLE_PACKAGE"
else
  build_new_package
  package_action="CREATED_IMMUTABLE_PACKAGE"
fi

bundle_size="$(stat -c '%s' "$bundle")"
bundle_sha="$(awk '{print $1}' "$sha_file")"

ln -sfn "$package_root" "$package_parent/current"
mkdir -p "$WORKBENCH_ROOT/last-good"
ln -sfn "$package_root" "$WORKBENCH_ROOT/last-good/$REQUEST_ID"

publish_mode="NETCUP_LOCAL_POINTER"
rm -rf "$OUT_ROOT/metadata" "$OUT_ROOT/upload"
mkdir -p "$OUT_ROOT/metadata"
cp -a "$manifest" "$OUT_ROOT/metadata/manifest.json"
cp -a "$sha_file" "$OUT_ROOT/metadata/$(basename "$sha_file")"

if (( bundle_size <= GITHUB_UPLOAD_LIMIT_BYTES )); then
  publish_mode="GITHUB_ARTIFACT_AND_NETCUP_LOCAL"
  mkdir -p "$OUT_ROOT/upload"
  cp --reflink=auto "$bundle" "$OUT_ROOT/upload/"
fi

python3 - "$OUT_ROOT/publish-decision.json" "$publish_mode" "$bundle" \
  "$bundle_size" "$bundle_sha" "$GITHUB_UPLOAD_LIMIT_BYTES" "$package_id" \
  "$package_action" <<'PY'
import datetime, json, pathlib, sys
out, mode, local_path, size, sha, limit, package_id, action = sys.argv[1:]
payload = {
    "schema": "netcup-size-aware-publication-v3",
    "package_id": package_id,
    "package_action": action,
    "publish_mode": mode,
    "bundle_size_bytes": int(size),
    "bundle_sha256": sha,
    "github_upload_threshold_bytes": int(limit),
    "netcup_local_path": local_path,
    "github_bundle_included": mode == "GITHUB_ARTIFACT_AND_NETCUP_LOCAL",
    "publication_decision_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY

cat > "$OUT_ROOT/summary.txt" <<EOF
REQUEST_ID=$REQUEST_ID
PACKAGE_ID=$package_id
PACKAGE_ACTION=$package_action
CLASSIFICATION=NETCUP_WORK_PASS_PACKAGE
PUBLISH_MODE=$publish_mode
BUNDLE_SIZE_BYTES=$bundle_size
BUNDLE_SHA256=$bundle_sha
NETCUP_LOCAL_PATH=$bundle
GITHUB_UPLOAD_THRESHOLD_BYTES=$GITHUB_UPLOAD_LIMIT_BYTES
LEAN_EXECUTION=NONE_PACKAGING_ONLY
EOF
cat "$OUT_ROOT/summary.txt"
