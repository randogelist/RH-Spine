#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXPECTED_HOST="v2202607376101477840"
IMAGE_TAG="${NETCUP_LEAN_IMAGE_TAG:-randogelist/netcup-lean-workbench:lean-4.33.1-v1}"
CONTAINER_NAME="${NETCUP_LEAN_CONTAINER_NAME:-netcup-lean-workbench}"
CANDIDATE_NAME="${CONTAINER_NAME}-candidate"
GATEWAY_ROOT="/home/ghrunner/netcup-gpt-endpoint"
WORKBENCH_ROOT="/home/ghrunner/netcup-lean-workbench"
TOKEN_FILE="/home/ghrunner/.config/netcup-gpt-endpoint/token"
REPORT_DIR="$REPO_ROOT/ci-results/netcup-lean-container-bootstrap"
MIN_FREE_BYTES="${NETCUP_CONTAINER_MIN_FREE_BYTES:-16106127360}"
HOST_PORT=19433
CANDIDATE_PORT=19434

mkdir -p "$REPORT_DIR"
exec > >(tee "$REPORT_DIR/bootstrap.log") 2>&1

status="FAILED"
rollback="NOT_NEEDED"

write_result() {
  local rc=$?
  python3 - "$REPORT_DIR/result.json" "$status" "$rc" "$rollback" "$IMAGE_TAG" "$CONTAINER_NAME" <<'PY'
import datetime, json, pathlib, socket, sys
out, status, rc, rollback, image, container = sys.argv[1:]
payload = {
    "schema": "netcup-persistent-lean-container-bootstrap-v1",
    "status": status,
    "exit_code": int(rc),
    "rollback": rollback,
    "image": image,
    "container": container,
    "hostname": socket.gethostname(),
    "gateway": "http://127.0.0.1:19433",
    "github_request_model": "HTTP_TO_EXISTING_CONTAINER",
    "new_container_per_request": False,
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'),
    "evidence_ceiling": "INFRASTRUCTURE_READY_ONLY",
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY
  exit "$rc"
}
trap write_result EXIT

[[ "$(hostname)" == "$EXPECTED_HOST" ]] || { echo "HOST_IDENTITY_MISMATCH"; exit 20; }
[[ -s "$TOKEN_FILE" ]] || { echo "GATEWAY_TOKEN_MISSING"; exit 21; }
[[ -f "$REPO_ROOT/ops/netcup-lean-container/Dockerfile" ]] || { echo "DOCKERFILE_MISSING"; exit 22; }
[[ -f "$GATEWAY_ROOT/service/server.py" ]] || { echo "PERSISTENT_GATEWAY_SOURCE_MISSING"; exit 23; }

as_root() {
  if sudo -n true >/dev/null 2>&1; then
    sudo -n "$@"
  elif [[ -n "${NETCUP_ROOT_PASSWORD:-}" ]]; then
    printf '%s\n' "$NETCUP_ROOT_PASSWORD" | sudo -S -p '' "$@"
  else
    echo "OBSTRUCTION: root privilege is required to access Docker and provision the persistent container." >&2
    return 77
  fi
}

free_bytes="$(df -B1 --output=avail / | tail -n1 | tr -d ' ')"
echo "root_free_bytes=$free_bytes"
echo "minimum_required_bytes=$MIN_FREE_BYTES"
if (( free_bytes < MIN_FREE_BYTES )); then
  echo "OBSTRUCTION: insufficient disk space for a durable Lean image and retained caches."
  exit 30
fi

as_root docker version > "$REPORT_DIR/docker-version.txt"
as_root docker info > "$REPORT_DIR/docker-info.txt"
mkdir -p "$WORKBENCH_ROOT" "$WORKBENCH_ROOT/inbox" "$WORKBENCH_ROOT/endpoints" \
  "$WORKBENCH_ROOT/last-good" "$WORKBENCH_ROOT/artifacts"

# Build once. Subsequent requests do not build or create a container.
as_root docker build \
  --pull \
  --build-arg LEAN_TOOLCHAIN=leanprover/lean4:v4.33.1 \
  --build-arg WORK_UID=1001 \
  --build-arg WORK_GID=1001 \
  --tag "$IMAGE_TAG" \
  --file "$REPO_ROOT/ops/netcup-lean-container/Dockerfile" \
  "$REPO_ROOT/ops/netcup-lean-container"

remove_container() {
  local name="$1"
  if as_root docker container inspect "$name" >/dev/null 2>&1; then
    as_root docker rm -f "$name" >/dev/null
  fi
}

create_container() {
  local name="$1" host_port="$2" restart_policy="$3"
  as_root docker create \
    --name "$name" \
    --hostname "$EXPECTED_HOST-lean" \
    --restart "$restart_policy" \
    --user 1001:1001 \
    --publish "127.0.0.1:${host_port}:19433" \
    --mount "type=bind,src=$GATEWAY_ROOT,dst=/gateway" \
    --mount "type=bind,src=$TOKEN_FILE,dst=/run/secrets/netcup-gpt-token,readonly" \
    --mount "type=bind,src=/srv/rh-spine-runners,dst=/srv/rh-spine-runners,readonly" \
    --mount "type=bind,src=$WORKBENCH_ROOT,dst=/workbench" \
    --health-cmd 'curl --fail --silent http://127.0.0.1:19433/v1/health >/dev/null || exit 1' \
    --health-interval 20s \
    --health-timeout 5s \
    --health-retries 3 \
    "$IMAGE_TAG" \
    python3 /gateway/service/server.py \
      --host 0.0.0.0 \
      --port 19433 \
      --root /gateway \
      --token-file /run/secrets/netcup-gpt-token \
      --allowed-source-roots /srv/rh-spine-runners,/workbench/inbox
}

wait_health() {
  local port="$1"
  for _ in $(seq 1 60); do
    if curl --fail --silent --show-error --max-time 3 \
        "http://127.0.0.1:${port}/v1/health" > "$REPORT_DIR/health-${port}.json"; then
      return 0
    fi
    sleep 2
  done
  return 1
}

# Validate the image and gateway on an alternate port before touching the active host service.
remove_container "$CANDIDATE_NAME"
create_container "$CANDIDATE_NAME" "$CANDIDATE_PORT" "no"
as_root docker start "$CANDIDATE_NAME" >/dev/null
if ! wait_health "$CANDIDATE_PORT"; then
  as_root docker logs "$CANDIDATE_NAME" > "$REPORT_DIR/candidate.log" 2>&1 || true
  remove_container "$CANDIDATE_NAME"
  echo "CANDIDATE_CONTAINER_HEALTH_FAILED"
  exit 31
fi
remove_container "$CANDIDATE_NAME"

# Record current endpoint state and refuse a switch while a request is active.
curl --fail --silent --show-error "http://127.0.0.1:${HOST_PORT}/v1/health" \
  > "$REPORT_DIR/host-health-before.json"
python3 - "$REPORT_DIR/host-health-before.json" <<'PY'
import json, sys
health = json.load(open(sys.argv[1]))
assert health["status"] == "OK", health
assert health.get("active_request") is None, health
PY

# Disable the rootless host watchdog so it cannot compete for port 19433.
if command -v crontab >/dev/null 2>&1; then
  old="$(mktemp)"; new="$(mktemp)"
  crontab -l > "$old" 2>/dev/null || true
  python3 - "$old" "$new" <<'PY'
import pathlib, sys
lines = pathlib.Path(sys.argv[1]).read_text().splitlines()
out, skip = [], False
for line in lines:
    if line == '# BEGIN NETCUP GPT ENDPOINT WATCHDOG':
        skip = True
        continue
    if line == '# END NETCUP GPT ENDPOINT WATCHDOG':
        skip = False
        continue
    if not skip:
        out.append(line)
pathlib.Path(sys.argv[2]).write_text(('\n'.join(out).rstrip() + '\n') if out else '')
PY
  crontab "$new"
  rm -f "$old" "$new"
fi

# Stop only the validated host gateway process.
if [[ -s "$GATEWAY_ROOT/gateway.pid" ]]; then
  pid="$(cat "$GATEWAY_ROOT/gateway.pid" 2>/dev/null || true)"
  if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
    cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)"
    if [[ "$cmdline" == *"$GATEWAY_ROOT/service/server.py"* ]]; then
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 15); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    fi
  fi
fi

remove_container "$CONTAINER_NAME"
create_container "$CONTAINER_NAME" "$HOST_PORT" "unless-stopped"
as_root docker start "$CONTAINER_NAME" >/dev/null

if ! wait_health "$HOST_PORT"; then
  rollback="HOST_SERVICE_RESTORED"
  as_root docker logs "$CONTAINER_NAME" > "$REPORT_DIR/container.log" 2>&1 || true
  remove_container "$CONTAINER_NAME"
  RUNNER_TRACKING_ID="" nohup setsid "$GATEWAY_ROOT/service/start-user.sh" \
    >> "$GATEWAY_ROOT/service.log" 2>&1 < /dev/null &
  echo $! > "$GATEWAY_ROOT/gateway.pid"
  echo "CONTAINER_SWITCH_HEALTH_FAILED; host service restored"
  exit 32
fi

as_root docker inspect "$CONTAINER_NAME" > "$REPORT_DIR/container-inspect.json"
as_root docker image inspect "$IMAGE_TAG" > "$REPORT_DIR/image-inspect.json"
as_root docker ps --filter "name=^/${CONTAINER_NAME}$" --no-trunc \
  > "$REPORT_DIR/container-ps.txt"

python3 - "$REPORT_DIR/health-${HOST_PORT}.json" <<'PY'
import json, sys
health = json.load(open(sys.argv[1]))
assert health["status"] == "OK", health
assert health["hostname"] == "v2202607376101477840-lean", health
assert health["execution_policy"]["github_transport_invokes_lean"] is False, health
PY

status="PASS"
echo "PERSISTENT_LEAN_CONTAINER=READY"
echo "CONTAINER_NAME=$CONTAINER_NAME"
echo "IMAGE_TAG=$IMAGE_TAG"
echo "REQUEST_MODEL=HTTP_TO_EXISTING_CONTAINER"
echo "NEW_CONTAINER_PER_REQUEST=false"
echo "GITHUB_JOB_PROOF_COMPILATION=NONE"
