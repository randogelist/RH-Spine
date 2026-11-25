# Persistent Netcup Lean workbench

This patch keeps the Netcup compiler environment warm and reusable. It has two
phases.

## Phase 1 — active now: persistent host workbench

The existing Netcup GPT service remains alive under:

```text
/home/ghrunner/netcup-gpt-endpoint
```

Its exact work trees, dependency cache, generated `lake-manifest.json`, and
compiled endpoint modules persist between ChatGPT requests. The packaging
workflow copies an already successful work pass into:

```text
/home/ghrunner/netcup-lean-workbench/endpoints/<request-id>/<package-id>/
```

No Lean command is executed during packaging. The package contains the exact
source, the project's `.olean` and `.ilean` import surface, the manifest, and
the work-pass audit material.

Publication is size-aware:

```text
bundle <= configured threshold
  -> retain locally and upload the bundle to GitHub Actions artifacts

bundle > configured threshold
  -> retain locally and upload only a hash-addressed pointer and manifest
```

## Phase 2 — staged: persistent Docker compiler service

The Docker design creates one long-lived container:

```text
name:    netcup-lean-workbench
image:   randogelist/netcup-lean-workbench:lean-4.33.1-v1
restart: unless-stopped
```

The container runs the existing GPT gateway itself. It mounts the existing
persistent service root and cache, so the already compiled endpoint and Mathlib
packages survive the switch:

```text
/home/ghrunner/netcup-gpt-endpoint -> /gateway
/srv/rh-spine-runners             -> /srv/rh-spine-runners (read-only)
/home/ghrunner/netcup-lean-workbench -> /workbench
```

Ordinary CI transport never creates or starts a fresh container. It only sends
an HTTP work request to the existing loopback service at `127.0.0.1:19433`.
The persistent container performs Lean/Lake execution on Netcup.

## Current blockers observed externally

```text
Docker CLI:             installed
Docker daemon:          running
Docker socket access:   denied to ghrunner
Rootless Docker:        not ready
Root filesystem:        approximately 3.4 GiB free of 503 GiB
```

The rootless probe found subordinate UID/GID ranges but no `newuidmap`,
`newgidmap`, `slirp4netns`, `fuse-overlayfs`, user lingering, or rootless socket.
Therefore the reliable route is a one-time root-managed bootstrap after the
root password has been rotated and stored as the protected RH-Spine Actions
secret `NETCUP_ROOT_PASSWORD`.

The container bootstrap is intentionally not triggered by adding its workflow.
It runs only after the reviewed request template is copied to:

```text
NETCUP_LEAN_CONTAINER_BOOTSTRAP_REQUEST.json
```

with `enabled=true` and all storage/privilege preconditions satisfied.

## Evidence boundary

A packaged compiled interface remains a work-pass artifact:

```text
NETCUP_WORK_PASS_PACKAGE != NETCUP_FINAL_PASS
NETCUP_WORK_PASS_PACKAGE != CI_PUBLISHED_BINARY
NETCUP_WORK_PASS_PACKAGE != FROZEN_UNCONDITIONAL
```

No infrastructure operation proves GRH, NSE-B, or any open Spine constructor.
