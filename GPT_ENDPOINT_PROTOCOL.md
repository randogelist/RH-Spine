# Netcup GPT work-pass endpoint

This branch bootstraps a persistent Lean work-pass service on the authorized
Netcup host. The service binds only to `127.0.0.1:19433`. ChatGPT reaches it
through an existing repository-scoped self-hosted runner:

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
