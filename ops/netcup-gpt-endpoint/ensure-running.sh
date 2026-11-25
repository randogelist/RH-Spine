#!/usr/bin/env bash
set -euo pipefail

export HOME=/home/ghrunner
export PATH=/home/ghrunner/.elan/bin:/usr/local/bin:/usr/bin:/bin

INSTALL_ROOT="/home/ghrunner/netcup-gpt-endpoint"
SERVICE_ROOT="$INSTALL_ROOT/service"
ENDPOINT="http://127.0.0.1:19433"
PID_FILE="$INSTALL_ROOT/gateway.pid"
LOG_FILE="$INSTALL_ROOT/service.log"
WATCHDOG_LOG="$INSTALL_ROOT/watchdog.log"
LOCK_FILE="$INSTALL_ROOT/watchdog.lock"
HEARTBEAT_FILE="$INSTALL_ROOT/last-health.utc"
MODE="${1:-ensure}"

mkdir -p "$INSTALL_ROOT"
touch "$WATCHDOG_LOG"
chmod 0640 "$WATCHDOG_LOG" 2>/dev/null || true

lock_cleanup=""
if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK_FILE"
  flock -n 9 || exit 0
else
  lock_dir="$LOCK_FILE.d"
  mkdir "$lock_dir" 2>/dev/null || exit 0
  lock_cleanup="$lock_dir"
  trap '[[ -n "${lock_cleanup:-}" ]] && rmdir "$lock_cleanup" 2>/dev/null || true' EXIT
fi

healthy() {
  curl --fail --silent --show-error --max-time 3 \
    "$ENDPOINT/v1/health" >/dev/null 2>&1
}

record_heartbeat() {
  date -u +'%Y-%m-%dT%H:%M:%SZ' > "$HEARTBEAT_FILE"
}

if [[ "$MODE" != "--restart" ]] && healthy; then
  record_heartbeat
  exit 0
fi

stop_pid() {
  local pid="$1"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 0
  kill -0 "$pid" 2>/dev/null || return 0
  local cmdline=""
  if [[ -r "/proc/$pid/cmdline" ]]; then
    cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline")"
  fi
  if [[ "$cmdline" == *"$SERVICE_ROOT/server.py"* ]]; then
    kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 10); do
      kill -0 "$pid" 2>/dev/null || return 0
      sleep 1
    done
    kill -KILL "$pid" 2>/dev/null || true
  fi
}

if [[ -s "$PID_FILE" ]]; then
  stop_pid "$(cat "$PID_FILE" 2>/dev/null || true)"
fi
rm -f "$PID_FILE"

while IFS= read -r pid; do
  [[ -n "$pid" ]] && stop_pid "$pid"
done < <(pgrep -u "$(id -u)" -f "$SERVICE_ROOT/server.py.*--port 19433" 2>/dev/null || true)

if [[ ! -x "$SERVICE_ROOT/start-user.sh" ]]; then
  echo "$(date -u +'%Y-%m-%dT%H:%M:%SZ') WATCHDOG_START_FAILED missing=$SERVICE_ROOT/start-user.sh" \
    >> "$WATCHDOG_LOG"
  exit 31
fi

printf '%s WATCHDOG_START mode=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$MODE" \
  >> "$WATCHDOG_LOG"
RUNNER_TRACKING_ID="" nohup setsid "$SERVICE_ROOT/start-user.sh" \
  9>&- >> "$LOG_FILE" 2>&1 < /dev/null &
new_pid=$!
echo "$new_pid" > "$PID_FILE"
chmod 0640 "$PID_FILE" 2>/dev/null || true

disown "$new_pid" 2>/dev/null || true

for _ in $(seq 1 30); do
  if healthy; then
    record_heartbeat
    printf '%s WATCHDOG_HEALTHY pid=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$new_pid" \
      >> "$WATCHDOG_LOG"
    exit 0
  fi
  sleep 1
done

printf '%s WATCHDOG_HEALTH_FAILED pid=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$new_pid" \
  >> "$WATCHDOG_LOG"
tail -n 120 "$LOG_FILE" >> "$WATCHDOG_LOG" 2>/dev/null || true
exit 32
