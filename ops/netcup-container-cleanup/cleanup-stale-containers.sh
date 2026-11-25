#!/usr/bin/env bash
set -euo pipefail

REQUEST_FILE="${1:-NETCUP_CONTAINER_CLEANUP_REQUEST.json}"
EXPECTED_HOST="v2202607376101477840"
OUT="${GITHUB_WORKSPACE:-$PWD}/ci-results/netcup-container-cleanup"
mkdir -p "$OUT"

[[ "$(hostname)" == "$EXPECTED_HOST" ]] || {
  echo "HOST_IDENTITY_MISMATCH expected=$EXPECTED_HOST actual=$(hostname)" >&2
  exit 20
}
[[ -s "$REQUEST_FILE" ]] || { echo "missing request: $REQUEST_FILE" >&2; exit 21; }

mode=NONE
run_docker() { docker "$@"; }
if docker info >/dev/null 2>&1; then
  mode=DIRECT_DOCKER_SOCKET
elif sudo -n docker info >/dev/null 2>&1; then
  mode=PASSWORDLESS_SUDO
  run_docker() { sudo -n docker "$@"; }
elif [[ -n "${NETCUP_ROOT_PASSWORD:-}" ]] && \
     printf '%s\n' "$NETCUP_ROOT_PASSWORD" | sudo -S -p '' docker info >/dev/null 2>&1; then
  mode=PROTECTED_REPOSITORY_SECRET
  run_docker() {
    printf '%s\n' "$NETCUP_ROOT_PASSWORD" | sudo -S -p '' docker "$@"
  }
else
  echo "DOCKER_PRIVILEGE_ROUTE_BLOCKED" >&2
  exit 22
fi

mapfile -t request < <(python3 - "$REQUEST_FILE" <<'PY'
import json, re, sys
r = json.load(open(sys.argv[1]))
assert r.get("schema") == "netcup-container-cleanup-request-v1", r
assert r.get("enabled") is True, "cleanup request is not enabled"
assert r.get("host") == "v2202607376101477840", r
assert r.get("require_not_running") is True, r
for key in ("remove_images", "remove_volumes", "remove_networks", "broad_prune"):
    assert r.get(key) is False, (key, r)
minimum_age = r.get("minimum_age_hours")
assert isinstance(minimum_age, int) and minimum_age >= 24, minimum_age
ids = r.get("container_ids")
assert isinstance(ids, list) and ids, ids
assert len(ids) == len(set(ids)), "duplicate container IDs"
for cid in ids:
    assert isinstance(cid, str) and re.fullmatch(r"[0-9a-f]{64}", cid), cid
patterns = r.get("protected_name_patterns")
assert isinstance(patterns, list) and patterns, patterns
for p in patterns:
    assert isinstance(p, str) and 1 <= len(p) <= 128, p
print(minimum_age)
print(json.dumps(patterns))
for cid in ids:
    print(cid)
PY
)

minimum_age_hours="${request[0]}"
protected_patterns_json="${request[1]}"
container_ids=("${request[@]:2}")

run_docker system df -v > "$OUT/docker-system-df-before.txt" 2>&1
run_docker inspect "${container_ids[@]}" > "$OUT/inspect-before.json"

python3 - "$OUT/inspect-before.json" "$OUT/authorized-removals.txt" \
    "$minimum_age_hours" "$protected_patterns_json" <<'PY'
import datetime, json, pathlib, re, sys
source, destination, minimum_age, patterns_json = sys.argv[1:]
minimum_age = int(minimum_age)
patterns = [re.compile(x, re.I) for x in json.loads(patterns_json)]
items = json.load(open(source))
now = datetime.datetime.now(datetime.timezone.utc)
authorized = []
for item in items:
    cid = item["Id"]
    state = item.get("State", {})
    status = state.get("Status")
    name = item.get("Name", "").lstrip("/")
    labels = item.get("Config", {}).get("Labels") or {}
    assert not state.get("Running"), (cid, name, state)
    assert status in {"exited", "dead", "created"}, (cid, name, status)
    created = datetime.datetime.fromisoformat(item["Created"].replace("Z", "+00:00"))
    age_hours = (now - created).total_seconds() / 3600
    assert age_hours >= minimum_age, (cid, name, age_hours, minimum_age)
    assert labels.get("netcup.preserve") != "true", (cid, name, labels)
    assert not any(p.search(name) for p in patterns), (cid, name, "protected name")
    authorized.append((cid, name, status, age_hours))
pathlib.Path(destination).write_text(
    "".join(f"{cid}\t{name}\t{status}\t{age:.3f}\n" for cid, name, status, age in authorized)
)
print(json.dumps({
    "authorized_count": len(authorized),
    "authorized": [name for _, name, _, _ in authorized],
}, indent=2, sort_keys=True))
PY

removed=()
while IFS=$'\t' read -r cid name status age; do
  [[ -n "$cid" ]] || continue
  echo "REMOVING_STOPPED_CONTAINER id=$cid name=$name status=$status age_hours=$age"
  run_docker rm "$cid"
  removed+=("$cid")
done < "$OUT/authorized-removals.txt"

run_docker ps -a --no-trunc --format '{{json .}}' > "$OUT/containers-after.jsonl"
run_docker system df -v > "$OUT/docker-system-df-after.txt" 2>&1

python3 - "$OUT/result.json" "$mode" "$minimum_age_hours" \
    "$OUT/authorized-removals.txt" <<'PY'
import datetime, json, pathlib, sys
out, mode, minimum_age, removals = sys.argv[1:]
rows = []
for line in pathlib.Path(removals).read_text().splitlines():
    cid, name, status, age = line.split("\t")
    rows.append({
        "id": cid,
        "name": name,
        "prior_status": status,
        "age_hours": float(age),
    })
payload = {
    "schema": "netcup-container-cleanup-result-v1",
    "status": "PASS",
    "hostname": "v2202607376101477840",
    "privilege_mode": mode,
    "minimum_age_hours": int(minimum_age),
    "removed_container_count": len(rows),
    "removed_containers": rows,
    "running_containers_removed": False,
    "images_removed": False,
    "volumes_removed": False,
    "networks_removed": False,
    "broad_prune_used": False,
    "lean_execution": "NONE",
    "completed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY

cat > "$OUT/summary.txt" <<EOF
CONTAINER_CLEANUP=PASS
PRIVILEGE_MODE=$mode
REMOVED_CONTAINER_COUNT=${#removed[@]}
RUNNING_CONTAINERS_REMOVED=NO
IMAGES_REMOVED=NO
VOLUMES_REMOVED=NO
NETWORKS_REMOVED=NO
BROAD_PRUNE_USED=NO
LEAN_EXECUTION=NONE
EOF
cat "$OUT/summary.txt"
