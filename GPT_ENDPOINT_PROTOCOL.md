# Netcup GPT work-pass endpoint

This patch hardens the persistent Lean work-pass service on the authorized
Netcup host. It does not modify `randogelist/workflows-paradise`.

The service binds only to `127.0.0.1:19433`. ChatGPT reaches it through the
repository-scoped self-hosted runner:

```text
ChatGPT GitHub connector
  -> exact request commit
  -> transport-only GitHub job on the Netcup runner
  -> loopback POST /v1/work-passes
  -> persistent Netcup service invokes Lean/Lake
  -> transport-only job retrieves result and uploads evidence
```

The GitHub job never invokes `lean`, `lake`, or `elan`. It checks out and moves
source, posts a request, polls status, and uploads the result. Lean execution is
performed by the persistent service process on the Netcup machine.

## Persistent connection modes

The installer prefers a root-managed system service when the repository-scoped
`NETCUP_ROOT_PASSWORD` secret or passwordless sudo is available:

```text
SYSTEMD_SYSTEM
```

When root elevation is unavailable, it installs a rootless self-healing mode:

```text
USER_WATCHDOG_CRONTAB
```

The rootless mode installs:

```text
/home/ghrunner/netcup-gpt-endpoint/service/ensure-running.sh
```

and two idempotent crontab entries for the `ghrunner` account:

```text
@reboot  ensure-running.sh
* * * * * ensure-running.sh
```

The watchdog is lock-protected, probes `/v1/health`, records a heartbeat, and
restarts only the matching endpoint process when health is lost. The service is
started with an empty `RUNNER_TRACKING_ID` so GitHub runner orphan cleanup does
not remove the persistent Netcup process after a transport job exits.

Persistence evidence is retained under:

```text
ci-results/netcup-gpt-endpoint-bootstrap/
  bootstrap.log
  health.json
  result.json
  crontab.txt              # rootless mode
  systemd-active.txt       # system mode
  systemd-enabled.txt      # system mode
```

## Local API

```text
GET  /v1/health
POST /v1/work-passes
GET  /v1/work-passes/{request_id}
GET  /v1/work-passes/{request_id}/result
GET  /v1/work-passes/{request_id}/log
GET  /openapi.json
```

All work-pass routes require a bearer token stored only on Netcup at:

```text
/home/ghrunner/.config/netcup-gpt-endpoint/token
```

The service is loopback-only; the token is never committed or uploaded.

## Connection profile

Non-secret recovery metadata is recorded in:

```text
NETCUP_CONNECTION_PROFILE.json
```

The profile stores host identity, runner labels, local endpoint paths,
persistence policy, and credential reference names. It stores no secret value.

## Request directory

```text
gpt-requests/<request-id>/
  request.json
  project/
    lean-toolchain
    lakefile.lean
    ... Lean source ...
```

`request.json` is committed without `payload_path`; it uses
`payload_relative_path`. The transport script resolves that path inside the
exact checked-out GitHub workspace and adds the absolute local path only to the
loopback POST.

## Evidence ceiling

```text
successful service result = NETCUP_WORK_PASS
NETCUP_WORK_PASS != NETCUP_FINAL_PASS
NETCUP_WORK_PASS != CI_PUBLISHED_BINARY
```

The endpoint is not a finalizer and emits no closure signal.
