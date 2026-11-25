#!/usr/bin/env bash
set -euo pipefail

REFERENCE="${1:?usage: materialize-artifact.sh ALIAS_OR_ID_OR_DIGEST DESTINATION}"
DESTINATION="${2:?usage: materialize-artifact.sh ALIAS_OR_ID_OR_DIGEST DESTINATION}"
MIRROR_ROOT="${NETCUP_GITHUB_ARTIFACT_ROOT:-/home/ghrunner/netcup-github-artifacts}"

case "$REFERENCE" in
  ''|*[!A-Za-z0-9._-]*) echo "unsafe artifact reference: $REFERENCE" >&2; exit 20 ;;
esac

candidate=""
if [[ -L "$MIRROR_ROOT/aliases/$REFERENCE" || -d "$MIRROR_ROOT/aliases/$REFERENCE" ]]; then
  candidate="$MIRROR_ROOT/aliases/$REFERENCE"
elif [[ -L "$MIRROR_ROOT/by-id/$REFERENCE" || -d "$MIRROR_ROOT/by-id/$REFERENCE" ]]; then
  candidate="$MIRROR_ROOT/by-id/$REFERENCE"
elif [[ -L "$MIRROR_ROOT/by-digest/sha256/$REFERENCE" || -d "$MIRROR_ROOT/by-digest/sha256/$REFERENCE" ]]; then
  candidate="$MIRROR_ROOT/by-digest/sha256/$REFERENCE"
else
  echo "artifact mirror reference not found: $REFERENCE" >&2
  exit 21
fi

canonical="$(readlink -f "$candidate")"
receipt="$canonical/mirror-receipt.json"
archive="$canonical/artifact.zip"
sha_file="$canonical/artifact.zip.sha256"

[[ -s "$receipt" ]] || { echo "mirror receipt missing: $receipt" >&2; exit 22; }
storage_mode="$(python3 - "$receipt" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
assert r["schema"] == "netcup-github-artifact-mirror-receipt-v1", r
assert r["status"] == "PASS", r
print(r["storage_mode"])
PY
)"
[[ "$storage_mode" == "FULL_COPY" ]] || {
  echo "artifact is pointer-only and cannot be materialized without redownload: $REFERENCE" >&2
  exit 23
}
[[ -s "$archive" && -s "$sha_file" ]] || {
  echo "full-copy mirror incomplete: $canonical" >&2
  exit 24
}

(
  cd "$canonical"
  sha256sum -c artifact.zip.sha256
)

python3 - "$archive" <<'PY'
import pathlib, stat, sys, zipfile
archive = pathlib.Path(sys.argv[1])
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
PY

parent="$(dirname "$DESTINATION")"
mkdir -p "$parent"
tmp="$(mktemp -d "$parent/.artifact-materialize.XXXXXX")"
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT
python3 - "$archive" "$tmp" <<'PY'
import pathlib, sys, zipfile
archive = pathlib.Path(sys.argv[1])
destination = pathlib.Path(sys.argv[2])
with zipfile.ZipFile(archive) as z:
    z.extractall(destination)
PY

rm -rf "$DESTINATION"
mv "$tmp" "$DESTINATION"
trap - EXIT

cp "$receipt" "$DESTINATION/.netcup-mirror-receipt.json"
python3 - "$DESTINATION/.netcup-materialization.json" "$REFERENCE" "$canonical" \
    "$DESTINATION" "$receipt" <<'PY'
import datetime, hashlib, json, pathlib, sys
out, reference, canonical, destination, receipt_path = sys.argv[1:]
r = json.load(open(receipt_path))
payload = {
    "schema": "netcup-github-artifact-materialization-v1",
    "reference": reference,
    "canonical_mirror_path": canonical,
    "destination": destination,
    "artifact_id": r["artifact_id"],
    "artifact_digest": r["artifact_digest"],
    "storage_mode": r["storage_mode"],
    "materialized_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "lean_execution": "NONE",
    "docker_execution": "NONE",
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY

echo "ARTIFACT_MATERIALIZATION=PASS"
echo "REFERENCE=$REFERENCE"
echo "DESTINATION=$DESTINATION"
echo "LEAN_EXECUTION=NONE"
echo "DOCKER_EXECUTION=NONE"
