#!/usr/bin/env bash
set -euo pipefail

REQUEST_ID="${1:-NSEB-ENDPOINTS-WORK-0001}"
DESTINATION="${2:-${PWD}/.netcup-endpoints/${REQUEST_ID}}"
WORKBENCH_ROOT="${NETCUP_LEAN_WORKBENCH_ROOT:-/home/ghrunner/netcup-lean-workbench}"

case "$REQUEST_ID" in
  ''|*[!A-Za-z0-9._-]*) echo "invalid request id" >&2; exit 20 ;;
esac

current="$WORKBENCH_ROOT/endpoints/$REQUEST_ID/current"
[[ -L "$current" || -d "$current" ]] || { echo "no current package for $REQUEST_ID" >&2; exit 21; }
package_root="$(readlink -f "$current")"
manifest="$package_root/stage/manifest.json"
bundle="$(find "$package_root" -maxdepth 1 -type f -name '*.thin.tar.zst' -print -quit)"
sha_file="$bundle.sha256"

[[ -s "$manifest" && -s "$bundle" && -s "$sha_file" ]] || {
  echo "incomplete current package: $package_root" >&2
  exit 22
}

(
  cd "$(dirname "$bundle")"
  sha256sum -c "$(basename "$sha_file")"
)

python3 - "$manifest" "$REQUEST_ID" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1]))
assert manifest["schema"] == "netcup-lean-endpoint-package-v3", manifest
assert manifest["request_id"] == sys.argv[2], manifest
assert manifest["classification"] == "NETCUP_WORK_PASS_PACKAGE", manifest
assert manifest["reproducibility"]["checksum_sidecar_uses_bundle_basename"] is True, manifest
assert manifest["reproducibility"]["package_id_is_immutable"] is True, manifest
PY

listing="$(mktemp)"
zstd -dc "$bundle" | tar -tf - > "$listing"
python3 - "$listing" <<'PY'
import pathlib, sys
for raw in pathlib.Path(sys.argv[1]).read_text().splitlines():
    p = pathlib.PurePosixPath(raw)
    if p.is_absolute() or ".." in p.parts:
        raise SystemExit(f"unsafe archive member: {raw}")
PY
rm -f "$listing"

parent="$(dirname "$DESTINATION")"
mkdir -p "$parent"
tmp="$(mktemp -d "$parent/.checkout.XXXXXX")"
cleanup() { rm -rf "$tmp"; }
trap cleanup EXIT
zstd -dc "$bundle" | tar -xf - -C "$tmp"

# Verify the package-internal file inventory after extraction.
(
  cd "$tmp"
  sha256sum -c files.sha256
)

rm -rf "$DESTINATION"
mv "$tmp" "$DESTINATION"
trap - EXIT

cat > "$DESTINATION/endpoint-env.sh" <<EOF
export NETCUP_ENDPOINT_PACKAGE_ROOT=$(printf '%q' "$DESTINATION")
export LEAN_PATH=$(printf '%q' "$DESTINATION/lib/lean")\${LEAN_PATH:+:\$LEAN_PATH}
EOF
chmod 0640 "$DESTINATION/endpoint-env.sh"

python3 - "$DESTINATION/checkout.json" "$REQUEST_ID" "$package_root" "$bundle" \
    "$DESTINATION" "$manifest" <<'PY'
import datetime, hashlib, json, pathlib, sys
out, request_id, package_root, bundle, destination, manifest_path = sys.argv[1:]
h = hashlib.sha256(pathlib.Path(bundle).read_bytes()).hexdigest()
manifest = json.load(open(manifest_path))
payload = {
    "schema": "netcup-compiled-endpoint-checkout-v3",
    "request_id": request_id,
    "package_id": manifest["package_id"],
    "source_package_root": package_root,
    "bundle": bundle,
    "bundle_sha256": h,
    "destination": destination,
    "lean_path": str(pathlib.Path(destination) / "lib" / "lean"),
    "verified_internal_file_inventory": True,
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'),
    "lean_execution": "NONE_CHECKOUT_ONLY",
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY

echo "COMPILED_ENDPOINT_CHECKOUT=PASS"
echo "source $DESTINATION/endpoint-env.sh"
