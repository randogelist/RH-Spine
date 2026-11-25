#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXPECTED_HOST="v2202607376101477840"
INSTALL_ROOT="/home/ghrunner/netcup-gpt-endpoint"
SERVICE_ROOT="$INSTALL_ROOT/service"
TOKEN_DIR="/home/ghrunner/.config/netcup-gpt-endpoint"
TOKEN_FILE="$TOKEN_DIR/token"
PORT=19433
REPORT_DIR="$REPO_ROOT/ci-results/netcup-gpt-endpoint-bootstrap"
mkdir -p "$REPORT_DIR"
exec > >(tee "$REPORT_DIR/bootstrap.log") 2>&1

status="FAILED"
persistence_mode="NONE"
sudo_mode="NONE"

write_result() {
  local code=$?
  local token_sha=""
  if [[ -f "$TOKEN_FILE" ]]; then
    token_sha="$(sha256sum "$TOKEN_FILE" | awk '{print $1}')"
  fi
  python3 - "$REPORT_DIR" "$status" "$code" "$persistence_mode" "$sudo_mode" "$token_sha" <<'PY'
import json, pathlib, socket, sys, datetime
out = pathlib.Path(sys.argv[1])
payload = {
    "schema": "netcup-gpt-endpoint-bootstrap-result-v1",
    "status": sys.argv[2],
    "exit_code": int(sys.argv[3]),
    "persistence_mode": sys.argv[4],
    "sudo_mode": sys.argv[5],
    "token_sha256": sys.argv[6] or None,
    "hostname": socket.gethostname(),
    "service_url": "http://127.0.0.1:19433",
    "public_exposure": "NONE_LOOPBACK_ONLY",
    "github_role": "TRANSPORT_ONLY_NO_LEAN",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z'),
}
(out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY
  exit "$code"
}
trap write_result EXIT

actual_host="$(hostname)"
if [[ "$actual_host" != "$EXPECTED_HOST" ]]; then
  echo "HOST_IDENTITY_MISMATCH expected=$EXPECTED_HOST actual=$actual_host"
  exit 20
fi

echo "hostname=$actual_host"
echo "runner_name=${RUNNER_NAME:-UNKNOWN}"
echo "user=$(id -un) uid=$(id -u)"
echo "lean_execution=NONE_BOOTSTRAP_ONLY"

install -d -m 0750 "$INSTALL_ROOT" "$SERVICE_ROOT" "$TOKEN_DIR"
install -d -m 0750 /home/ghrunner/.cache /home/ghrunner/.elan
install -m 0750 "$REPO_ROOT/ops/netcup-gpt-endpoint/server.py" "$SERVICE_ROOT/server.py"
install -m 0640 "$REPO_ROOT/ops/netcup-gpt-endpoint/openapi.json" "$SERVICE_ROOT/openapi.json"

if [[ ! -s "$TOKEN_FILE" ]]; then
  umask 077
  python3 - <<'PY' > "$TOKEN_FILE"
import secrets
print(secrets.token_urlsafe(48))
PY
  chmod 0600 "$TOKEN_FILE"
fi

cat > "$SERVICE_ROOT/start-user.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
export HOME=/home/ghrunner
export PATH=/home/ghrunner/.elan/bin:/usr/local/bin:/usr/bin:/bin
exec /usr/bin/python3 "$SERVICE_ROOT/server.py" \
  --host 127.0.0.1 \
  --port $PORT \
  --root "$INSTALL_ROOT" \
  --token-file "$TOKEN_FILE" \
  --allowed-source-roots /srv/rh-spine-runners,/home/ghrunner/netcup-gpt-transport
EOF
chmod 0750 "$SERVICE_ROOT/start-user.sh"

as_root() {
  if sudo -n true >/dev/null 2>&1; then
    sudo_mode="PASSWORDLESS"
    sudo -n "$@"
  elif [[ -n "${NETCUP_ROOT_PASSWORD:-}" ]]; then
    sudo_mode="REPOSITORY_SECRET"
    printf '%s\n' "$NETCUP_ROOT_PASSWORD" | sudo -S -p '' "$@"
  else
    return 77
  fi
}

unit_tmp="$(mktemp)"
cat > "$unit_tmp" <<EOF
[Unit]
Description=Netcup GPT Lean work-pass gateway
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ghrunner
Group=ghrunner
WorkingDirectory=$SERVICE_ROOT
Environment=HOME=/home/ghrunner
Environment=PATH=/home/ghrunner/.elan/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$SERVICE_ROOT/start-user.sh
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=$INSTALL_ROOT /home/ghrunner/.cache /home/ghrunner/.elan /home/ghrunner/.config/netcup-gpt-endpoint

[Install]
WantedBy=multi-user.target
EOF

if as_root install -m 0644 "$unit_tmp" /etc/systemd/system/netcup-gpt-endpoint.service; then
  as_root systemctl daemon-reload
  as_root systemctl enable --now netcup-gpt-endpoint.service
  persistence_mode="SYSTEMD_SYSTEM"
else
  echo "SYSTEMD_INSTALL_OBSTRUCTED: no noninteractive sudo; using user-space fallback"
  sudo_mode="UNAVAILABLE"
  if [[ -f "$INSTALL_ROOT/gateway.pid" ]]; then
    old_pid="$(cat "$INSTALL_ROOT/gateway.pid" || true)"
    if [[ "$old_pid" =~ ^[0-9]+$ ]]; then kill "$old_pid" 2>/dev/null || true; fi
  fi
  RUNNER_TRACKING_ID="" nohup setsid "$SERVICE_ROOT/start-user.sh" \
    > "$INSTALL_ROOT/service.log" 2>&1 < /dev/null &
  echo $! > "$INSTALL_ROOT/gateway.pid"
  if command -v crontab >/dev/null 2>&1; then
    current="$(crontab -l 2>/dev/null || true)"
    marker="# netcup-gpt-endpoint"
    if ! grep -Fq "$marker" <<<"$current"; then
      {
        printf '%s\n' "$current"
        printf '%s\n' "$marker"
        printf '@reboot RUNNER_TRACKING_ID= %q >> %q 2>&1\n' \
          "$SERVICE_ROOT/start-user.sh" "$INSTALL_ROOT/service.log"
      } | crontab -
    fi
    persistence_mode="USER_NOHUP_CRONTAB"
  else
    persistence_mode="USER_NOHUP_ONLY"
  fi
fi
rm -f "$unit_tmp"

for _ in $(seq 1 30); do
  if curl --fail --silent --show-error "http://127.0.0.1:$PORT/v1/health" \
      > "$REPORT_DIR/health.json"; then
    break
  fi
  sleep 1
done

if [[ ! -s "$REPORT_DIR/health.json" ]]; then
  echo "HEALTH_PROBE_FAILED"
  if [[ "$persistence_mode" == "SYSTEMD_SYSTEM" ]]; then
    as_root systemctl status --no-pager netcup-gpt-endpoint.service || true
    as_root journalctl -u netcup-gpt-endpoint.service --no-pager -n 120 || true
  else
    tail -n 120 "$INSTALL_ROOT/service.log" || true
  fi
  exit 30
fi

python3 - "$REPORT_DIR/health.json" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1])
data = json.loads(p.read_text())
assert data["status"] == "OK", data
assert data["hostname"] == "v2202607376101477840", data
assert data["execution_policy"]["github_transport_invokes_lean"] is False, data
print(json.dumps(data, indent=2, sort_keys=True))
PY

if [[ "$persistence_mode" == "SYSTEMD_SYSTEM" ]]; then
  as_root systemctl is-active netcup-gpt-endpoint.service | tee "$REPORT_DIR/systemd-active.txt"
  as_root systemctl is-enabled netcup-gpt-endpoint.service | tee "$REPORT_DIR/systemd-enabled.txt"
fi

status="PASS"
echo "NETCUP_GPT_ENDPOINT_BOOTSTRAP=PASS"
echo "persistence_mode=$persistence_mode"
echo "service_url=http://127.0.0.1:$PORT"
echo "public_exposure=NONE_LOOPBACK_ONLY"
