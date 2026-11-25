#!/usr/bin/env bash
set -euo pipefail

[[ "$(id -un)" == "ghrunner" ]] || { echo "GHRUNNER_REQUIRED" >&2; exit 20; }
[[ "$(hostname)" == "v2202607376101477840" ]] || { echo "HOST_IDENTITY_MISMATCH" >&2; exit 21; }

OUT="${GITHUB_WORKSPACE:-$PWD}/ci-results/netcup-user-state-prune"
mkdir -p "$OUT"
exec > >(tee "$OUT/prune.log") 2>&1

STARTED_UTC="$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
BEFORE_AVAILABLE="$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')"
STATUS="FAILED"
CACHE_STATUS="NOT_RUN"
REMOVED_CACHE_COUNT=0
REMOVED_CACHE_BYTES=0

finish() {
  rc=$?
  AFTER_AVAILABLE="$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')"
  FREED_BYTES=$(( AFTER_AVAILABLE - BEFORE_AVAILABLE ))
  python3 - "$OUT/result.json" "$STATUS" "$rc" "$STARTED_UTC" \
    "$BEFORE_AVAILABLE" "$AFTER_AVAILABLE" "$FREED_BYTES" "$CACHE_STATUS" \
    "$REMOVED_CACHE_COUNT" "$REMOVED_CACHE_BYTES" <<'PY'
import datetime, json, pathlib, sys
out, status, rc, started, before, after, freed, cache_status, count, reported = sys.argv[1:]
payload = {
    "schema": "netcup-user-state-prune-result-v1",
    "hostname": "v2202607376101477840",
    "status": status,
    "exit_code": int(rc),
    "started_utc": started,
    "completed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "root_available_before_bytes": int(before),
    "root_available_after_bytes": int(after),
    "root_space_reclaimed_bytes": int(freed),
    "verifier_cache_status": cache_status,
    "removed_verifier_cache_count": int(count),
    "removed_verifier_cache_bytes_reported": int(reported),
    "docker_changes": "NONE",
    "root_changes": "NONE",
    "protected_paths": [
        "/home/ghrunner/netcup-gpt-endpoint",
        "/home/ghrunner/netcup-lean-workbench",
        "/home/ghrunner/netcup-github-artifacts",
        "/home/ghrunner/.cache/rh-published-rightzf-premise-free",
        "/home/ghrunner/.cache/rh-published-rightzf-zeta-direct",
    ],
    "lean_execution": "NONE",
    "evidence_promotion": False,
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY
  exit "$rc"
}
trap finish EXIT

printf '=== BEFORE ===\n'
df -hT / | tee "$OUT/filesystem-before.txt"
printf 'root_available_before_bytes=%s\n' "$BEFORE_AVAILABLE"

for path in \
  /home/ghrunner/netcup-gpt-endpoint \
  /home/ghrunner/netcup-lean-workbench \
  /home/ghrunner/netcup-github-artifacts \
  /home/ghrunner/.cache/rh-published-rightzf-premise-free \
  /home/ghrunner/.cache/rh-published-rightzf-zeta-direct; do
  [[ -e "$path" ]] || { echo "PROTECTED_PATH_MISSING=$path"; exit 22; }
done

curl --fail --silent --show-error --max-time 5 \
  http://127.0.0.1:19433/v1/health > "$OUT/health-before.json"
python3 - "$OUT/health-before.json" <<'PY'
import json, sys
h = json.load(open(sys.argv[1]))
assert h["status"] == "OK", h
assert h["hostname"] == "v2202607376101477840", h
assert h.get("active_request") in (None, ""), h
print("PERSISTENT_LEAN_GATEWAY_BEFORE=HEALTHY_IDLE")
PY

if pgrep -af '(^|/)(lean|lake|elan)( |$)' > "$OUT/active-lean-processes.txt" 2>&1; then
  CACHE_STATUS="SKIPPED_ACTIVE_LEAN_PROCESS"
  cat "$OUT/active-lean-processes.txt"
  exit 30
fi

CACHE_ROOT=/home/ghrunner/.cache/rh-spine-verifier/deps
PROJECT_ROOT=/home/ghrunner/.cache/rh-spine-verifier/project
[[ -d "$CACHE_ROOT" ]] || { CACHE_STATUS="CACHE_ROOT_ABSENT"; STATUS="PASS"; exit 0; }

find "$CACHE_ROOT" -mindepth 1 -maxdepth 1 -type d \
  -printf '%T@ %f\n' | sort -nr > "$OUT/verifier-cache-order.txt"

# Preserve the newest three cache keys and any key referenced by an open file.
head -n 3 "$OUT/verifier-cache-order.txt" | awk '{print $2}' \
  > "$OUT/verifier-cache-keep.txt"
for fd in /proc/[0-9]*/fd/*; do
  target="$(readlink -f "$fd" 2>/dev/null || true)"
  case "$target" in
    "$CACHE_ROOT"/*)
      rest="${target#"$CACHE_ROOT"/}"
      printf '%s\n' "${rest%%/*}" >> "$OUT/verifier-cache-keep.txt"
      ;;
  esac
done
sort -u -o "$OUT/verifier-cache-keep.txt" "$OUT/verifier-cache-keep.txt"

: > "$OUT/verifier-cache-delete.txt"
while read -r mtime key; do
  [[ "$key" =~ ^[0-9a-f]{64}$ ]] || continue
  grep -Fxq "$key" "$OUT/verifier-cache-keep.txt" && continue
  path="$CACHE_ROOT/$key"
  [[ "$(realpath -m "$path")" == "$CACHE_ROOT/$key" ]] || exit 40
  [[ -d "$path" && ! -L "$path" ]] || continue
  age_seconds=$(( $(date +%s) - ${mtime%.*} ))
  (( age_seconds >= 86400 )) || continue
  bytes="$(du -sb "$path" | awk '{print $1}')"
  printf '%s %s %s\n' "$key" "$bytes" "$path" \
    | tee -a "$OUT/verifier-cache-delete.txt"
done < "$OUT/verifier-cache-order.txt"

while read -r key bytes path; do
  [[ "$key" =~ ^[0-9a-f]{64}$ ]] || exit 41
  [[ "$path" == "$CACHE_ROOT/$key" ]] || exit 42
  rm -rf --one-file-system -- "$path"
  if [[ -d "$PROJECT_ROOT/$key" && ! -L "$PROJECT_ROOT/$key" ]]; then
    rm -rf --one-file-system -- "$PROJECT_ROOT/$key"
  fi
  REMOVED_CACHE_COUNT=$((REMOVED_CACHE_COUNT + 1))
  REMOVED_CACHE_BYTES=$((REMOVED_CACHE_BYTES + bytes))
  printf '%s %s\n' "$key" "$bytes" | tee -a "$OUT/removed-verifier-caches.txt"
done < "$OUT/verifier-cache-delete.txt"

# Remove only old runner-owned temporary files, not repositories, action caches, or runner binaries.
find /srv/rh-spine-runners -path '*/_work/_temp/*' -xdev -user ghrunner \
  -type f -mtime +3 -delete 2>/dev/null || true
find /srv/rh-spine-runners -path '*/_diag/*' -xdev -user ghrunner \
  -type f -mtime +14 -delete 2>/dev/null || true

curl --fail --silent --show-error --max-time 5 \
  http://127.0.0.1:19433/v1/health > "$OUT/health-after.json"
python3 - "$OUT/health-after.json" <<'PY'
import json, sys
h = json.load(open(sys.argv[1]))
assert h["status"] == "OK", h
assert h["hostname"] == "v2202607376101477840", h
print("PERSISTENT_LEAN_GATEWAY_AFTER=HEALTHY")
PY

test -s /home/ghrunner/netcup-lean-workbench/endpoints/NSEB-ENDPOINTS-WORK-0001/current/stage/manifest.json
test -d /home/ghrunner/netcup-github-artifacts

df -hT / | tee "$OUT/filesystem-after.txt"
CACHE_STATUS="PRUNED_OLD_KEYS_KEEP_NEWEST_THREE_AND_ACTIVE"
STATUS="PASS"
echo "NETCUP_USER_STATE_PRUNE=PASS"
echo "REMOVED_VERIFIER_CACHE_COUNT=$REMOVED_CACHE_COUNT"
echo "REMOVED_VERIFIER_CACHE_BYTES_REPORTED=$REMOVED_CACHE_BYTES"
echo "DOCKER_CHANGES=NONE"
echo "LEAN_EXECUTION=NONE"
