# DIRECT_NETCUP_WORK_LANE_v1 — activation candidate

## Authority and scope

Provider: randogelist/workflows-paradise@911540d4d2909ed1a99291b609a07e242167a61a.
Project: NSE_FEFFERMAN_B_0001; Spine_0001. This is operational, not proof evidence.

No GitHub Actions job for routine bridge assembly. No local Lean/Lake. The
persistent compiler service on authorized Netcup executes all Lean operations.
GitHub stores source and release metadata, and later verifies/publishes final
receipts. An unavailable direct transport is an obstruction, not permission to
use the runner as a compiler courier.

## Current transport and next activation

The previously verified service listens at 127.0.0.1:19433 on Netcup.
It accepts server-side payload paths, not uploaded client source. The historical
GitHub self-hosted runner courier is not a direct ChatGPT-to-Netcup connection.
Direct SSH was previously refused; no SSH connector or externally accessible
authenticated HTTP connector has been established in the current session.
Neither Docker control nor a direct external transport is confirmed now.

Preferred: a durable authenticated HTTPS/MCP connector to a narrow service,
or a restricted SSH tunnel to the loopback service. Keep host keys, API tokens,
private keys and signing keys in the respective secret stores; never Git.
A separate trusted local SSH terminal may use the included client once a
tunnel is established. Do not expose the existing path-based API publicly.

Alternative if inbound access remains blocked: provision a private,
dedicated GitHub data-only mailbox once, with a scoped GitHub App on Netcup
that polls authorized immutable request records and writes immutable result
records. No Actions events, no arbitrary shell, no Lean in the mailbox
transport. This alternative is a proposal only, not deployed.

## Existing API client

`ops/bridge-brick/netcup-client.py` uses only the authenticated loopback API.
It supports health, status, result and log. Submitting a work-pass requires
the submit command with explicit --authorize-work-pass and a JSON request pointing to source already staged on Netcup.
The client does not copy or execute source, invoke SSH, or invoke Lean/Lake.
The API's old full-project work-pass operation can call lake update and is
not the final incremental implementation. No request has been submitted.

## Warm incremental workspace (next server-side implementation)

A fixed project profile must pin the project and canonical module names,
Lean binary/toolchain, dependency revisions, lake-manifest digest, permitted
source roots and parent brick digests. A workspace open operation must
validate these pins and attach read-only immutable dependency bricks.

A source upload operation must accept only bounded UTF-8 .lean overlays under
the permitted project namespace, check base and overlay hashes, reject
symlinks/traversal/duplicate names and never accept shell, arbitrary Lake
configuration or credentials. Only trusted source is executable; Lean
elaboration itself may execute code, so isolate it from signing keys, runner
credentials and other project workspaces using a dedicated restricted worker.

A work pass must serialize edits per workspace, require the previous revision
digest, compile only affected modules and return diagnostic logs. Use
copy-on-write or separate candidate build outputs: on failure retain
Last-Good unchanged. No lake update or cache get on ordinary requests;
dependency/toolchain mismatch fails closed. A timeout or compiler failure
is not a final pass. Keep the service persistent, not necessarily one Lean
process for every request.

Proposed operations (not yet implemented):
- POST /v2/workspaces: validate and attach one registered immutable profile.
- POST /v2/workspaces/{id}/overlays: stage a content-addressed source delta.
- POST /v2/workspaces/{id}/work-passes: compile only the affected modules.
- GET /v2/work-passes/{id}: status and diagnostics.
- POST /v2/final-passes: exact source commit finalizer, separate workspace.

## Acceptance ladder

1. DIRECT_TRANSPORT_HEALTH_PASS: no Lean invocation, no CI job.
2. DIRECT_SOURCE_STAGING_PASS: synthetic text only, no Lean invocation.
3. NETCUP_WORK_PASS: separately authorized trusted candidate, no CI.
4. NETCUP_FINAL_PASS: exact committed source, isolated finalizer, actual audit.
5. CI_PUBLISHED_BINARY: authenticated Netcup receipt and unchanged bundle.
6. NETCUP_MIRROR_PASS: exact published wrapper and inner bundle digests.
7. FROZEN_UNCONDITIONAL: exact canonical adjacent signature, no additional
   unresolved premise, matching evidence, immutable registry and tag.

Only the first two steps are infrastructure tests. The first two are not
yet executed. Do not activate the dormant release workflow until the
canonical envelope verifier and immutable finalizer are integrated.

The envelope verifier additionally reads the exact checked-out Git commit/tree using read-only Git commands. It authenticates the raw receipt using the proposed HMAC-SHA256 convention and checks the original compressed archive, regular binary members, and source pins. It has not yet been exercised against a genuine Netcup final receipt. OCI and mirror checks are separate pending release gates; the dormant YAML cannot publish or tag while blocked.

## Revised transport decision

The user approved an Actions relay when direct SSH is blocked. See `NETCUP_RELAY_PROTOCOL_v1.md` and `provider-proposals/NETCUP_RELAY_V1.md`. After provider adoption and explicit sync, the no-Actions development preference becomes no compiling Actions jobs, with an optional zero-job mailbox. Until that sync, the direct-only pinned contract remains authoritative and the new relay template is dormant.
