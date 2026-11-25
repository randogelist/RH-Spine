#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENDPOINT="http://127.0.0.1:19433"
TOKEN_FILE="/home/ghrunner/.config/netcup-gpt-endpoint/token"
OUT="$REPO_ROOT/ci-results/netcup-gpt-endpoint-requests"
mkdir -p "$OUT"
exec > >(tee "$OUT/transport.log") 2>&1

echo "NETCUP_GPT_TRANSPORT"
echo "hostname=$(hostname)"
echo "runner_name=${RUNNER_NAME:-UNKNOWN}"
echo "transport_invokes_lean=false"

[[ "$(hostname)" == "v2202607376101477840" ]] || {
  echo "HOST_IDENTITY_MISMATCH"; exit 20;
}
[[ -s "$TOKEN_FILE" ]] || {
  echo "GATEWAY_TOKEN_MISSING"; exit 21;
}

token="$(cat "$TOKEN_FILE")"
curl --fail --silent --show-error "$ENDPOINT/v1/health" | tee "$OUT/health.json"

mapfile -t request_files < <(find "$REPO_ROOT/gpt-requests" -mindepth 2 -maxdepth 2 -name request.json -type f | sort)
if [[ ${#request_files[@]} -eq 0 ]]; then
  echo "NO_REQUESTS_FOUND"
  exit 22
fi

overall=0
for request_file in "${request_files[@]}"; do
  request_dir="$(dirname "$request_file")"
  request_id="$(python3 - "$request_file" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))["request_id"])
PY
)"
  payload_rel="$(python3 - "$request_file" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))["payload_relative_path"])
PY
)"
  payload_abs="$REPO_ROOT/$payload_rel"
  result_dir="$OUT/$request_id"
  mkdir -p "$result_dir"
  effective="$result_dir/effective-request.json"
  python3 - "$request_file" "$payload_abs" "$effective" <<'PY'
import json, pathlib, sys
src, payload, out = sys.argv[1:]
data = json.load(open(src))
data.pop("payload_relative_path", None)
data["payload_path"] = str(pathlib.Path(payload).resolve())
pathlib.Path(out).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
PY

  echo "submit request_id=$request_id payload=$payload_abs"
  curl --fail-with-body --silent --show-error \
    -H "Authorization: Bearer $token" \
    -H 'Content-Type: application/json' \
    --data-binary "@$effective" \
    "$ENDPOINT/v1/work-passes" \
    | tee "$result_dir/submission.json"

  deadline=$(( $(date +%s) + 10800 ))
  status="UNKNOWN"
  while true; do
    state="$result_dir/state.json"
    curl --fail --silent --show-error \
      -H "Authorization: Bearer $token" \
      "$ENDPOINT/v1/work-passes/$request_id" > "$state"
    status="$(python3 - "$state" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))["status"])
PY
)"
    echo "request_id=$request_id status=$status"
    case "$status" in
      PASS|FAILED|TIMEOUT|REJECTED|INTERRUPTED) break ;;
    esac
    if (( $(date +%s) >= deadline )); then
      echo "TRANSPORT_POLL_TIMEOUT request_id=$request_id"
      overall=1
      break
    fi
    sleep 10
  done

  curl --fail --silent --show-error \
    -H "Authorization: Bearer $token" \
    "$ENDPOINT/v1/work-passes/$request_id/result" \
    > "$result_dir/result.json" || true
  curl --fail --silent --show-error \
    -H "Authorization: Bearer $token" \
    "$ENDPOINT/v1/work-passes/$request_id/log" \
    > "$result_dir/combined.log" || true

  if [[ "$status" != "PASS" ]]; then
    overall=1
  fi
done

exit "$overall"
