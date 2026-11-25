#!/usr/bin/env bash
set -euo pipefail

REQUEST_FILE="${1:?usage: mirror-artifact.sh REQUEST.json}"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
EXPECTED_HOST="v2202607376101477840"
MIRROR_ROOT="${NETCUP_GITHUB_ARTIFACT_ROOT:-/home/ghrunner/netcup-github-artifacts}"
WORKBENCH_ROOT="${NETCUP_LEAN_WORKBENCH_ROOT:-/home/ghrunner/netcup-lean-workbench}"
OUT_BASE="${GITHUB_WORKSPACE:-$PWD}/ci-results/netcup-github-artifact-mirror"

[[ "$(hostname)" == "$EXPECTED_HOST" ]] || {
  echo "HOST_IDENTITY_MISMATCH expected=$EXPECTED_HOST actual=$(hostname)" >&2
  exit 20
}
[[ -s "$REQUEST_FILE" ]] || { echo "missing request: $REQUEST_FILE" >&2; exit 21; }
[[ -n "$TOKEN" ]] || { echo "GitHub token unavailable" >&2; exit 22; }

mapfile -t fields < <(python3 - "$REQUEST_FILE" <<'PY'
import json, pathlib, re, sys
p = pathlib.Path(sys.argv[1]).resolve(strict=True)
r = json.loads(p.read_text())
assert r.get("schema") == "netcup-github-artifact-link-v1", r
patterns = {
    "repository": r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
    "expected_name": r"[A-Za-z0-9_.-]+",
    "alias": r"[A-Za-z0-9][A-Za-z0-9._-]{2,127}",
    "netcup_request_id": r"[A-Za-z0-9][A-Za-z0-9._-]{2,127}",
    "netcup_package_id": r"[A-Za-z0-9][A-Za-z0-9._-]{2,191}",
}
for key, pattern in patterns.items():
    value = r.get(key)
    assert isinstance(value, str) and re.fullmatch(pattern, value), (key, value)
artifact_id = r.get("artifact_id")
run_id = r.get("expected_run_id")
assert isinstance(artifact_id, int) and artifact_id > 0
assert isinstance(run_id, int) and run_id > 0
digest = r.get("expected_digest")
assert isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest), digest
max_bytes = r.get("max_full_copy_bytes", 536870912)
reserve = r.get("min_free_reserve_bytes", 2147483648)
assert isinstance(max_bytes, int) and 0 <= max_bytes <= 20_000_000_000
assert isinstance(reserve, int) and 0 <= reserve <= 100_000_000_000
assert r.get("storage_policy") in {"AUTO_FULL_OR_POINTER", "FULL_REQUIRED", "POINTER_ONLY"}
for value in (
    r["repository"], str(artifact_id), r["expected_name"], digest,
    str(run_id), r["alias"], r["netcup_request_id"], r["netcup_package_id"],
    r["storage_policy"], str(max_bytes), str(reserve),
    "true" if r.get("materialize_test", False) else "false",
):
    print(value)
PY
)

repository="${fields[0]}"
artifact_id="${fields[1]}"
expected_name="${fields[2]}"
expected_digest="${fields[3]}"
expected_run_id="${fields[4]}"
alias_name="${fields[5]}"
netcup_request_id="${fields[6]}"
netcup_package_id="${fields[7]}"
storage_policy="${fields[8]}"
max_full_copy_bytes="${fields[9]}"
min_free_reserve_bytes="${fields[10]}"
materialize_test="${fields[11]}"

digest_hex="${expected_digest#sha256:}"
repo_slug="${repository//\//__}"
repo_root="$MIRROR_ROOT/repos/$repo_slug"
canonical="$repo_root/artifacts/${artifact_id}-${digest_hex}"
lock_root="$MIRROR_ROOT/locks"
out="$OUT_BASE/$alias_name"
metadata_tmp="$(mktemp)"

cleanup() { rm -f "$metadata_tmp"; }
trap cleanup EXIT

mkdir -p "$repo_root/artifacts" "$MIRROR_ROOT/by-id" \
  "$MIRROR_ROOT/by-digest/sha256" "$MIRROR_ROOT/aliases" \
  "$lock_root" "$out" "$WORKBENCH_ROOT/github-artifact-links"

api="https://api.github.com/repos/$repository/actions/artifacts/$artifact_id"
curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  "$api" > "$metadata_tmp"

mapfile -t meta < <(python3 - "$metadata_tmp" "$artifact_id" "$expected_name" \
    "$expected_digest" "$expected_run_id" <<'PY'
import json, re, sys
p, expected_id, expected_name, expected_digest, expected_run = sys.argv[1:]
m = json.load(open(p))
assert m["id"] == int(expected_id), m
assert m["name"] == expected_name, m
assert m.get("expired") is False, m
assert m.get("workflow_run", {}).get("id") == int(expected_run), m
size = m.get("size_in_bytes")
assert isinstance(size, int) and size >= 0, m
digest = m.get("digest") or expected_digest
assert re.fullmatch(r"sha256:[0-9a-f]{64}", digest), digest
assert digest == expected_digest, (digest, expected_digest)
url = m.get("archive_download_url")
assert isinstance(url, str) and url.startswith("https://api.github.com/"), url
print(size)
print(digest)
print(url)
print(m.get("created_at") or "")
print(m.get("expires_at") or "")
PY
)
artifact_size="${meta[0]}"
metadata_digest="${meta[1]}"
archive_url="${meta[2]}"
created_at="${meta[3]}"
expires_at="${meta[4]}"

exec 9>"$lock_root/artifact-$artifact_id.lock"
flock 9

available_bytes="$(df -B1 --output=avail "$MIRROR_ROOT" | tail -n 1 | tr -d ' ')"
storage_mode=""
decision_reason=""
case "$storage_policy" in
  POINTER_ONLY)
    storage_mode="POINTER_ONLY"
    decision_reason="REQUESTED_POINTER_ONLY"
    ;;
  FULL_REQUIRED)
    if (( available_bytes < artifact_size + min_free_reserve_bytes )); then
      echo "FULL_REQUIRED_BUT_INSUFFICIENT_SPACE available=$available_bytes size=$artifact_size reserve=$min_free_reserve_bytes" >&2
      exit 30
    fi
    storage_mode="FULL_COPY"
    decision_reason="FULL_REQUIRED"
    ;;
  AUTO_FULL_OR_POINTER)
    if (( artifact_size > max_full_copy_bytes )); then
      storage_mode="POINTER_ONLY"
      decision_reason="ARTIFACT_EXCEEDS_FULL_COPY_LIMIT"
    elif (( available_bytes < artifact_size + min_free_reserve_bytes )); then
      storage_mode="POINTER_ONLY"
      decision_reason="INSUFFICIENT_SPACE_AFTER_RESERVE"
    else
      storage_mode="FULL_COPY"
      decision_reason="SIZE_AND_SPACE_POLICY_PERMIT_FULL_COPY"
    fi
    ;;
esac

action=""
if [[ -d "$canonical" ]]; then
  action="REUSED_IMMUTABLE_MIRROR"
  python3 - "$canonical/mirror-receipt.json" "$artifact_id" "$expected_digest" "$storage_mode" <<'PY'
import json, sys
p, artifact_id, digest, requested_mode = sys.argv[1:]
r = json.load(open(p))
assert r["artifact_id"] == int(artifact_id), r
assert r["artifact_digest"] == digest, r
# A full mirror satisfies a later pointer request; a pointer does not silently upgrade.
assert r["storage_mode"] == requested_mode or (
    r["storage_mode"] == "FULL_COPY" and requested_mode == "POINTER_ONLY"
), (r, requested_mode)
PY
  storage_mode="$(python3 - "$canonical/mirror-receipt.json" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))["storage_mode"])
PY
)"
  if [[ "$storage_mode" == "FULL_COPY" ]]; then
    (
      cd "$canonical"
      sha256sum -c artifact.zip.sha256
    )
  fi
else
  action="CREATED_IMMUTABLE_MIRROR"
  stage="$(mktemp -d "$repo_root/artifacts/.${artifact_id}-${digest_hex}.staging.XXXXXX")"
  stage_cleanup() { rm -rf "$stage"; }
  trap 'stage_cleanup; cleanup' EXIT
  cp "$metadata_tmp" "$stage/github-metadata.json"

  if [[ "$storage_mode" == "FULL_COPY" ]]; then
    curl --fail-with-body --silent --show-error --location \
      -H "Authorization: Bearer $TOKEN" \
      -H "Accept: application/vnd.github+json" \
      -H "X-GitHub-Api-Version: 2022-11-28" \
      "$archive_url" > "$stage/artifact.zip"
    actual_digest="$(sha256sum "$stage/artifact.zip" | awk '{print $1}')"
    [[ "$actual_digest" == "$digest_hex" ]] || {
      echo "ARTIFACT_DIGEST_MISMATCH expected=$digest_hex actual=$actual_digest" >&2
      exit 31
    }
    printf '%s  %s\n' "$actual_digest" artifact.zip > "$stage/artifact.zip.sha256"
    python3 - "$stage/artifact.zip" "$stage/contents.json" <<'PY'
import json, pathlib, stat, sys, zipfile
archive, output = map(pathlib.Path, sys.argv[1:])
items = []
with zipfile.ZipFile(archive) as z:
    bad = z.testzip()
    if bad is not None:
        raise SystemExit(f"corrupt ZIP member: {bad}")
    for info in z.infolist():
        p = pathlib.PurePosixPath(info.filename)
        if p.is_absolute() or ".." in p.parts:
            raise SystemExit(f"unsafe ZIP member: {info.filename}")
        mode = info.external_attr >> 16
        if stat.S_ISLNK(mode):
            raise SystemExit(f"ZIP symlink forbidden: {info.filename}")
        items.append({
            "name": info.filename,
            "compressed_size": info.compress_size,
            "uncompressed_size": info.file_size,
            "crc32": f"{info.CRC:08x}",
        })
output.write_text(json.dumps({
    "schema": "netcup-github-artifact-contents-v1",
    "member_count": len(items),
    "members": items,
}, indent=2, sort_keys=True) + "\n")
PY
  fi

  python3 - "$stage/mirror-receipt.json" "$REQUEST_FILE" "$metadata_tmp" \
      "$repository" "$artifact_id" "$expected_name" "$expected_digest" \
      "$expected_run_id" "$alias_name" "$netcup_request_id" "$netcup_package_id" \
      "$storage_mode" "$decision_reason" "$artifact_size" "$available_bytes" \
      "$max_full_copy_bytes" "$min_free_reserve_bytes" "$canonical" <<'PY'
import datetime, json, pathlib, socket, sys
(
    out, request_path, metadata_path, repository, artifact_id, name, digest,
    run_id, alias, request_id, package_id, storage_mode, reason, size,
    available, max_bytes, reserve, canonical,
) = sys.argv[1:]
request = json.load(open(request_path))
metadata = json.load(open(metadata_path))
payload = {
    "schema": "netcup-github-artifact-mirror-receipt-v1",
    "status": "PASS",
    "classification": "ARTIFACT_MIRROR_RECEIPT_ONLY",
    "repository": repository,
    "artifact_id": int(artifact_id),
    "artifact_name": name,
    "artifact_digest": digest,
    "workflow_run_id": int(run_id),
    "artifact_size_bytes": int(size),
    "alias": alias,
    "netcup_request_id": request_id,
    "netcup_package_id": package_id,
    "storage_mode": storage_mode,
    "decision_reason": reason,
    "available_bytes_before": int(available),
    "max_full_copy_bytes": int(max_bytes),
    "min_free_reserve_bytes": int(reserve),
    "canonical_path": canonical,
    "github_archive_download_url": metadata["archive_download_url"],
    "github_created_at": metadata.get("created_at"),
    "github_expires_at": metadata.get("expires_at"),
    "host": socket.gethostname(),
    "mirrored_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "request": request,
    "lean_execution": "NONE",
    "docker_execution": "NONE",
    "non_implications": [
        "ARTIFACT_MIRROR_RECEIPT != NETCUP_WORK_PASS",
        "ARTIFACT_MIRROR_RECEIPT != NETCUP_FINAL_PASS",
        "ARTIFACT_MIRROR_RECEIPT != CI_PUBLISHED_BINARY",
    ],
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

  if [[ -e "$canonical" ]]; then
    echo "IMMUTABILITY_CONFLICT: canonical path appeared during staging: $canonical" >&2
    exit 32
  fi
  mv "$stage" "$canonical"
  trap cleanup EXIT
fi

ln -sfn "$canonical" "$MIRROR_ROOT/by-id/$artifact_id"
ln -sfn "$canonical" "$MIRROR_ROOT/by-digest/sha256/$digest_hex"
ln -sfn "$canonical" "$MIRROR_ROOT/aliases/$alias_name"

package_manifest="$WORKBENCH_ROOT/endpoints/$netcup_request_id/$netcup_package_id/stage/manifest.json"
[[ -s "$package_manifest" ]] || {
  echo "linked Netcup package manifest missing: $package_manifest" >&2
  exit 33
}
python3 - "$package_manifest" "$netcup_package_id" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
assert m["package_id"] == sys.argv[2], m
PY

link_record="$WORKBENCH_ROOT/github-artifact-links/$netcup_package_id.json"
link_tmp="$link_record.tmp.$$"
python3 - "$link_tmp" "$canonical/mirror-receipt.json" "$package_manifest" <<'PY'
import datetime, json, pathlib, sys
out, receipt_path, package_manifest_path = sys.argv[1:]
r = json.load(open(receipt_path))
p = json.load(open(package_manifest_path))
link = {
    "schema": "netcup-package-github-artifact-link-v1",
    "netcup_package_id": p["package_id"],
    "netcup_request_id": p["request_id"],
    "github_repository": r["repository"],
    "github_artifact_id": r["artifact_id"],
    "github_artifact_name": r["artifact_name"],
    "github_artifact_digest": r["artifact_digest"],
    "github_workflow_run_id": r["workflow_run_id"],
    "mirror_storage_mode": r["storage_mode"],
    "mirror_canonical_path": r["canonical_path"],
    "linked_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "evidence_promotion": False,
}
pathlib.Path(out).write_text(json.dumps(link, indent=2, sort_keys=True) + "\n")
PY
if [[ -s "$link_record" ]]; then
  cmp -s "$link_record" "$link_tmp" || {
    # Timestamps may differ; compare the immutable identity fields instead.
    python3 - "$link_record" "$link_tmp" <<'PY'
import json, sys
old, new = (json.load(open(p)) for p in sys.argv[1:])
for key in (
    "netcup_package_id", "netcup_request_id", "github_repository",
    "github_artifact_id", "github_artifact_digest", "mirror_canonical_path",
):
    assert old[key] == new[key], (key, old, new)
PY
  }
  rm -f "$link_tmp"
else
  mv "$link_tmp" "$link_record"
fi

cp "$canonical/mirror-receipt.json" "$out/mirror-receipt.json"
cp "$canonical/github-metadata.json" "$out/github-metadata.json"
cp "$link_record" "$out/package-link.json"
if [[ -f "$canonical/contents.json" ]]; then
  cp "$canonical/contents.json" "$out/contents.json"
fi

cat > "$out/summary.txt" <<EOF
MIRROR_STATUS=PASS
MIRROR_ACTION=$action
STORAGE_MODE=$storage_mode
DECISION_REASON=$decision_reason
REPOSITORY=$repository
ARTIFACT_ID=$artifact_id
ARTIFACT_DIGEST=$expected_digest
ARTIFACT_SIZE_BYTES=$artifact_size
ALIAS=$alias_name
NETCUP_PACKAGE_ID=$netcup_package_id
CANONICAL_PATH=$canonical
LEAN_EXECUTION=NONE
DOCKER_EXECUTION=NONE
EOF
cat "$out/summary.txt"

if [[ "$materialize_test" == "true" && "$storage_mode" == "FULL_COPY" ]]; then
  echo "MATERIALIZE_TEST_REQUESTED=true"
fi
