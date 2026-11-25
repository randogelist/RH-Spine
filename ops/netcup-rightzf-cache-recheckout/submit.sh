#!/usr/bin/env bash
set -euo pipefail

EXPECTED_HOST="v2202607376101477840"
ENDPOINT="http://127.0.0.1:19436"
TOKEN_FILE="/home/ghrunner/.config/netcup-gpt-endpoint/token"
REQUEST_DIR="cache-recheckout-requests/RIGHTZF-CACHE-RECHECKOUT-0001"
REQUEST_FILE="$REQUEST_DIR/request.json"
OUT="${GITHUB_WORKSPACE}/ci-results/netcup-rightzf-cache-recheckout"

test "$(hostname)" = "$EXPECTED_HOST"
mkdir -p "$OUT"
test -s "$TOKEN_FILE"
test -s "$REQUEST_FILE"
token="$(cat "$TOKEN_FILE")"

curl --fail --silent --show-error --max-time 5 \
  "$ENDPOINT/v1/health" > "$OUT/health.json"

effective="$OUT/effective-request.json"
python3 - "$REQUEST_FILE" "$GITHUB_WORKSPACE" "$effective" <<'PY'
import json
import pathlib
import sys

src, workspace, out = sys.argv[1:]
request = json.load(open(src))
rel = request.pop("cutout_relative_path")
path = pathlib.Path(workspace, rel).resolve()
root = pathlib.Path(workspace).resolve()
path.relative_to(root)
request["cutout_path"] = str(path)
pathlib.Path(out).write_text(
    json.dumps(request, indent=2, sort_keys=True) + "\n"
)
PY

request_id="$(
  python3 - "$effective" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))["request_id"])
PY
)"

echo "request_id=$request_id"
echo "github_transport_invokes_lean=false"
echo "lake_update=false"
echo "cache_get=false"
echo "lake_build=false"
echo "docker=false"

curl --fail-with-body --silent --show-error \
  -H "Authorization: Bearer $token" \
  -H 'Content-Type: application/json' \
  --data-binary "@$effective" \
  "$ENDPOINT/v1/recheckouts" \
  | tee "$OUT/submission.json"

deadline=$(( $(date +%s) + 15000 ))
status=UNKNOWN
while true; do
  curl --fail --silent --show-error \
    -H "Authorization: Bearer $token" \
    "$ENDPOINT/v1/recheckouts/$request_id" \
    > "$OUT/state.json"
  status="$(
    python3 - "$OUT/state.json" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))["status"])
PY
  )"
  echo "request_id=$request_id status=$status"
  case "$status" in
    PASS|FAILED|TIMEOUT|REJECTED|INTERRUPTED) break ;;
  esac
  if (( $(date +%s) >= deadline )); then
    echo "TRANSPORT_POLL_TIMEOUT"
    exit 31
  fi
  sleep 20
done

curl --fail --silent --show-error \
  -H "Authorization: Bearer $token" \
  "$ENDPOINT/v1/recheckouts/$request_id/result" \
  > "$OUT/result.json" || true
curl --fail --silent --show-error \
  -H "Authorization: Bearer $token" \
  "$ENDPOINT/v1/recheckouts/$request_id/log" \
  > "$OUT/combined.log" || true

persistent="/home/ghrunner/netcup-rightzf-cache-recheckout/results/$request_id"
if [[ -d "$persistent" ]]; then
  find "$persistent" -maxdepth 1 -type f \
    ! -name result.json ! -name combined.log \
    -exec cp -a -- {} "$OUT/" \;
fi

python3 - "$OUT/result.json" <<'PY'
import json
import sys

result = json.load(open(sys.argv[1]))
assert result["status"] == "PASS", result
assert result["classification"] == "NETCUP_WORK_PASS", result
assert result["provider_revision"] == \
    "58afe6f4b8167e8945f7c82954b0fc477541f9d0", result
assert result["provider_source_unchanged"] is True, result
assert result["provider_build_metadata_unchanged"] is True, result
assert result["lean_command"]["returncode"] == 0, result
assert result["commands_forbidden_and_not_run"] == [
    "lake update",
    "lake exe cache get",
    "lake build",
    "docker build",
    "docker run",
], result
print("RIGHTZF_CACHE_RECHECKOUT=PASS")
print(f"ELAPSED_SECONDS={result['elapsed_seconds']}")
print("UPSTREAM_RECOMPILATION=NONE")
print("GITHUB_WORKFLOW_LEAN_EXECUTION=NONE")
PY
