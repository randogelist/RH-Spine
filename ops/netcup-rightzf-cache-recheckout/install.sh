#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXPECTED_HOST="v2202607376101477840"
INSTALL_ROOT="/home/ghrunner/netcup-rightzf-cache-recheckout"
SERVICE_ROOT="$INSTALL_ROOT/service"
TOKEN_FILE="/home/ghrunner/.config/netcup-gpt-endpoint/token"
PORT=19436
REPORT_DIR="$REPO_ROOT/ci-results/netcup-rightzf-cache-recheckout-bootstrap"
PID_FILE="$INSTALL_ROOT/service.pid"
LOG_FILE="$INSTALL_ROOT/service.log"
WATCHDOG_LOG="$INSTALL_ROOT/watchdog.log"
CRON_BEGIN="# BEGIN NETCUP RIGHTZF CACHE RECHECKOUT"
CRON_END="# END NETCUP RIGHTZF CACHE RECHECKOUT"

mkdir -p "$REPORT_DIR"
exec > >(tee "$REPORT_DIR/bootstrap.log") 2>&1

status=FAILED

finish() {
  rc=$?
  python3 - "$REPORT_DIR/result.json" "$status" "$rc" <<'PY'
import datetime, json, pathlib, socket, sys
out, status, rc = sys.argv[1:]
payload = {
    "schema": "netcup-rightzf-cache-recheckout-bootstrap-result-v1",
    "status": status,
    "exit_code": int(rc),
    "hostname": socket.gethostname(),
    "service_url": "http://127.0.0.1:19436",
    "persistence_mode": "USER_WATCHDOG_CRONTAB",
    "public_exposure": "NONE_LOOPBACK_ONLY",
    "github_role": "TRANSPORT_ONLY_NO_LEAN",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
}
pathlib.Path(out).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY
  exit "$rc"
}
trap finish EXIT

test "$(hostname)" = "$EXPECTED_HOST"
test "$(id -un)" = "ghrunner"
test -s "$TOKEN_FILE"

install -d -m 0750 "$INSTALL_ROOT" "$SERVICE_ROOT"
install -m 0750 "$REPO_ROOT/ops/netcup-rightzf-cache-recheckout/server.py" \
  "$SERVICE_ROOT/server.py"

cat > "$SERVICE_ROOT/start.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export HOME=/home/ghrunner
export PATH=/home/ghrunner/.elan/bin:/usr/local/bin:/usr/bin:/bin
exec /usr/bin/python3 "$SERVICE_ROOT/server.py" \
  --host 127.0.0.1 \
  --port $PORT \
  --root "$INSTALL_ROOT" \
  --token-file "$TOKEN_FILE" \
  --allowed-source-roots /srv/rh-spine-runners \
  --max-timeout-seconds 14400
EOF
chmod 0750 "$SERVICE_ROOT/start.sh"

cat > "$SERVICE_ROOT/ensure-running.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
INSTALL_ROOT="$INSTALL_ROOT"
SERVICE_ROOT="$SERVICE_ROOT"
PID_FILE="$PID_FILE"
LOG_FILE="$LOG_FILE"
LOCK_FILE="$INSTALL_ROOT/watchdog.lock"
ENDPOINT="http://127.0.0.1:$PORT/v1/health"

mkdir -p "\$INSTALL_ROOT"
exec 9>"\$LOCK_FILE"
flock -n 9 || exit 0

if curl --fail --silent --show-error --max-time 3 "\$ENDPOINT" >/dev/null 2>&1; then
  date -u +'%Y-%m-%dT%H:%M:%SZ' > "\$INSTALL_ROOT/last-health.utc"
  exit 0
fi

if [[ -s "\$PID_FILE" ]]; then
  pid="\$(cat "\$PID_FILE" 2>/dev/null || true)"
  if [[ "\$pid" =~ ^[0-9]+$ ]] && kill -0 "\$pid" 2>/dev/null; then
    cmdline="\$(tr '\0' ' ' < "/proc/\$pid/cmdline" 2>/dev/null || true)"
    if [[ "\$cmdline" == *"\$SERVICE_ROOT/server.py"* ]]; then
      kill -TERM "\$pid" 2>/dev/null || true
      sleep 2
      kill -KILL "\$pid" 2>/dev/null || true
    fi
  fi
fi

while IFS= read -r pid; do
  [[ -n "\$pid" ]] && kill -TERM "\$pid" 2>/dev/null || true
done < <(pgrep -u "\$(id -u)" -f "\$SERVICE_ROOT/server.py.*--port $PORT" 2>/dev/null || true)

RUNNER_TRACKING_ID="" nohup setsid "\$SERVICE_ROOT/start.sh" \
  9>&- >> "\$LOG_FILE" 2>&1 < /dev/null &
new_pid=\$!
echo "\$new_pid" > "\$PID_FILE"
disown "\$new_pid" 2>/dev/null || true

for _ in \$(seq 1 30); do
  if curl --fail --silent --show-error --max-time 3 "\$ENDPOINT" >/dev/null 2>&1; then
    date -u +'%Y-%m-%dT%H:%M:%SZ' > "\$INSTALL_ROOT/last-health.utc"
    exit 0
  fi
  sleep 1
done
exit 31
EOF
chmod 0750 "$SERVICE_ROOT/ensure-running.sh"

"$SERVICE_ROOT/ensure-running.sh"

old="$(mktemp)"
new="$(mktemp)"
crontab -l > "$old" 2>/dev/null || true
python3 - "$old" "$new" "$CRON_BEGIN" "$CRON_END" "$SERVICE_ROOT" "$WATCHDOG_LOG" <<'PY'
import pathlib, sys
src, dst, begin, end, service_root, log = sys.argv[1:]
lines = pathlib.Path(src).read_text().splitlines()
out = []
skip = False
for line in lines:
    if line == begin:
        skip = True
        continue
    if line == end:
        skip = False
        continue
    if not skip:
        out.append(line)
while out and not out[-1].strip():
    out.pop()
watchdog = f"{service_root}/ensure-running.sh"
out.extend([
    begin,
    f"@reboot RUNNER_TRACKING_ID= {watchdog} >> {log} 2>&1",
    f"* * * * * RUNNER_TRACKING_ID= {watchdog} >> {log} 2>&1",
    end,
])
pathlib.Path(dst).write_text("\n".join(out) + "\n")
PY
crontab "$new"
rm -f "$old" "$new"
crontab -l > "$REPORT_DIR/crontab.txt"

curl --fail --silent --show-error --max-time 5 \
  "http://127.0.0.1:$PORT/v1/health" > "$REPORT_DIR/health.json"

python3 - "$REPORT_DIR/health.json" <<'PY'
import json, sys
h = json.load(open(sys.argv[1]))
assert h["status"] == "OK", h
assert h["hostname"] == "v2202607376101477840", h
assert h["provider"]["id"] == "PUBLISHED_RIGHTZF_PREMISE_FREE", h
assert h["provider"]["present"] is True, h
assert h["provider"]["compiled_build_present"] is True, h
assert h["execution_policy"]["github_transport_invokes_lean"] is False, h
assert h["execution_policy"]["lake_update"] is False, h
assert h["execution_policy"]["cache_get"] is False, h
assert h["execution_policy"]["lake_build"] is False, h
print(json.dumps(h, indent=2, sort_keys=True))
PY

status=PASS
echo "NETCUP_RIGHTZF_CACHE_RECHECKOUT_BOOTSTRAP=PASS"
echo "LEAN_EXECUTION=NONE"
echo "SERVICE_URL=http://127.0.0.1:$PORT"
