#!/usr/bin/env bash
set -euo pipefail

[[ "${EUID}" -eq 0 ]] || { echo "ROOT_REQUIRED" >&2; exit 20; }
[[ "$(hostname)" == "v2202607376101477840" ]] || {
  echo "HOST_IDENTITY_MISMATCH" >&2
  exit 21
}

OUT="${GITHUB_WORKSPACE:-/tmp}/ci-results/netcup-system-prune"
mkdir -p "$OUT"
exec > >(tee "$OUT/prune.log") 2>&1

STARTED_UTC="$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
BEFORE_AVAILABLE="$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')"
BEFORE_USED="$(df -B1 --output=used / | tail -n 1 | tr -d ' ')"
STATUS="FAILED"
DOCKER_STATUS="NOT_RUN"
CACHE_STATUS="NOT_RUN"
REMOVED_CONTAINER_COUNT=0
REMOVED_CACHE_COUNT=0
REMOVED_CACHE_BYTES=0

finish() {
  rc=$?
  AFTER_AVAILABLE="$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')"
  AFTER_USED="$(df -B1 --output=used / | tail -n 1 | tr -d ' ')"
  FREED_BYTES=$(( AFTER_AVAILABLE - BEFORE_AVAILABLE ))
  python3 - "$OUT/result.json" "$STATUS" "$rc" "$STARTED_UTC" \
    "$BEFORE_AVAILABLE" "$AFTER_AVAILABLE" "$FREED_BYTES" \
    "$DOCKER_STATUS" "$CACHE_STATUS" "$REMOVED_CONTAINER_COUNT" \
    "$REMOVED_CACHE_COUNT" "$REMOVED_CACHE_BYTES" <<'PY'
import datetime, json, pathlib, sys
(
    out, status, rc, started, before, after, freed, docker_status,
    cache_status, removed_containers, removed_caches, removed_cache_bytes,
) = sys.argv[1:]
payload = {
    "schema": "netcup-system-prune-result-v1",
    "hostname": "v2202607376101477840",
    "status": status,
    "exit_code": int(rc),
    "started_utc": started,
    "completed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
    "root_available_before_bytes": int(before),
    "root_available_after_bytes": int(after),
    "root_space_reclaimed_bytes": int(freed),
    "docker_status": docker_status,
    "verifier_cache_status": cache_status,
    "removed_container_count": int(removed_containers),
    "removed_verifier_cache_count": int(removed_caches),
    "removed_verifier_cache_bytes_reported": int(removed_cache_bytes),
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

printf '=== IDENTITY ===\n'
id
uname -a
printf 'started_utc=%s\n' "$STARTED_UTC"
printf 'root_available_before_bytes=%s\n' "$BEFORE_AVAILABLE"
df -hT /

printf '\n=== PROTECTED WORKBENCH HEALTH ===\n'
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

printf '\n=== DOCKER INVENTORY AND SAFE PRUNE ===\n'
if docker info >/dev/null 2>&1; then
  DOCKER_STATUS="AVAILABLE"
  docker version > "$OUT/docker-version.txt" 2>&1
  docker system df -v > "$OUT/docker-system-df-before.txt" 2>&1 || true
  docker ps -a --no-trunc --format '{{json .}}' > "$OUT/containers-before.jsonl"
  mapfile -t all_ids < <(docker ps -aq --no-trunc)
  if (( ${#all_ids[@]} )); then
    docker inspect "${all_ids[@]}" > "$OUT/container-inspect-before.json"
  else
    printf '[]\n' > "$OUT/container-inspect-before.json"
  fi

  python3 - "$OUT/container-inspect-before.json" "$OUT/stale-container-candidates.json" \
      "$OUT/stale-container-ids.txt" <<'PY'
import datetime, json, pathlib, re, sys
src, report, ids_out = sys.argv[1:]
items = json.load(open(src))
now = datetime.datetime.now(datetime.timezone.utc)
protected = re.compile(r"(netcup-lean-workbench|netcup-gpt|rh-spine|actions-runner|github-runner)", re.I)
rows = []
for item in items:
    state = item.get("State") or {}
    config = item.get("Config") or {}
    host = item.get("HostConfig") or {}
    name = (item.get("Name") or "").lstrip("/")
    created_raw = item.get("Created") or ""
    try:
        created = datetime.datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
        age_hours = (now - created).total_seconds() / 3600
    except Exception:
        age_hours = -1
    labels = config.get("Labels") or {}
    restart = ((host.get("RestartPolicy") or {}).get("Name") or "")
    is_protected = (
        bool(protected.search(name))
        or labels.get("netcup.preserve") == "true"
        or restart in {"always", "unless-stopped"}
    )
    candidate = (
        not state.get("Running", False)
        and state.get("Status") in {"exited", "dead", "created"}
        and age_hours >= 24
        and not is_protected
    )
    if candidate:
        rows.append({
            "id": item.get("Id"),
            "name": name,
            "image": config.get("Image"),
            "state": state.get("Status"),
            "exit_code": state.get("ExitCode"),
            "created": created_raw,
            "age_hours": age_hours,
            "restart_policy": restart,
            "labels": labels,
        })
pathlib.Path(report).write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n")
pathlib.Path(ids_out).write_text("".join(f"{row['id']}\n" for row in rows))
print(json.dumps({"stale_container_candidates": len(rows), "names": [r["name"] for r in rows]}, indent=2))
PY

  while IFS= read -r container_id; do
    [[ "$container_id" =~ ^[0-9a-f]{64}$ ]] || continue
    current_running="$(docker inspect -f '{{.State.Running}}' "$container_id")"
    [[ "$current_running" == "false" ]] || {
      echo "SKIP_BECAME_RUNNING=$container_id"
      continue
    }
    docker rm "$container_id" | tee -a "$OUT/removed-containers.txt"
    REMOVED_CONTAINER_COUNT=$((REMOVED_CONTAINER_COUNT + 1))
  done < "$OUT/stale-container-ids.txt"

  # Remove only unreferenced dangling image data and old dangling build cache.
  docker image prune -f --filter until=168h \
    | tee "$OUT/docker-image-prune.txt" || true
  docker builder prune -f --filter until=168h \
    | tee "$OUT/docker-builder-prune.txt" || true

  docker ps -a --no-trunc --format '{{json .}}' > "$OUT/containers-after.jsonl"
  docker system df -v > "$OUT/docker-system-df-after.txt" 2>&1 || true
  DOCKER_STATUS="PRUNED_SAFE_SCOPE"
else
  DOCKER_STATUS="UNAVAILABLE_EVEN_AS_ROOT"
  echo "DOCKER_UNAVAILABLE_EVEN_AS_ROOT"
fi

printf '\n=== VERIFIER CACHE PRUNE ===\n'
CACHE_ROOT=/home/ghrunner/.cache/rh-spine-verifier/deps
PROJECT_ROOT=/home/ghrunner/.cache/rh-spine-verifier/project
if [[ -d "$CACHE_ROOT" ]]; then
  # Do not alter dependency caches while any Lean/Lake process or gateway request is active.
  if pgrep -af '(^|/)(lean|lake|elan)( |$)' > "$OUT/active-lean-processes.txt" 2>&1; then
    CACHE_STATUS="SKIPPED_ACTIVE_LEAN_PROCESS"
    cat "$OUT/active-lean-processes.txt"
  else
    curl --fail --silent --show-error --max-time 5 \
      http://127.0.0.1:19433/v1/health > "$OUT/health-before-cache-prune.json"
    python3 - "$OUT/health-before-cache-prune.json" <<'PY'
import json, sys
h = json.load(open(sys.argv[1]))
assert h["status"] == "OK", h
assert h.get("active_request") in (None, ""), h
PY

    find "$CACHE_ROOT" -mindepth 1 -maxdepth 1 -type d \
      -printf '%T@ %f\n' | sort -nr > "$OUT/verifier-cache-order.txt"

    # Preserve the three newest caches plus any key referenced by a currently open file.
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
      printf '%s %s\n' "$key" "$bytes" >> "$OUT/removed-verifier-caches.txt"
    done < "$OUT/verifier-cache-delete.txt"

    CACHE_STATUS="PRUNED_OLD_KEYS_KEEP_NEWEST_THREE_AND_ACTIVE"
  fi
else
  CACHE_STATUS="CACHE_ROOT_ABSENT"
fi

printf '\n=== LOW-RISK SYSTEM HOUSEKEEPING ===\n'
apt-get clean || true
journalctl --vacuum-time=14d --vacuum-size=512M \
  | tee "$OUT/journal-vacuum.txt" || true

# Remove only stale GitHub-runner temporary files; never runner installations or work repositories.
find /srv/rh-spine-runners -path '*/_work/_temp/*' -xdev -mtime +3 \
  -type f -delete 2>/dev/null || true
find /srv/rh-spine-runners -path '*/_diag/*' -xdev -mtime +14 \
  -type f -delete 2>/dev/null || true

printf '\n=== FINAL HEALTH ===\n'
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
STATUS="PASS"
echo "NETCUP_SYSTEM_PRUNE=PASS"
echo "REMOVED_CONTAINER_COUNT=$REMOVED_CONTAINER_COUNT"
echo "REMOVED_VERIFIER_CACHE_COUNT=$REMOVED_CACHE_COUNT"
echo "REMOVED_VERIFIER_CACHE_BYTES_REPORTED=$REMOVED_CACHE_BYTES"
echo "LEAN_EXECUTION=NONE"
