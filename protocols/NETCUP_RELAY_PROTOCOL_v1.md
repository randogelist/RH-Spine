# NETCUP_RELAY_PROTOCOL_v1 — patch candidate

This supersedes the no-Actions-transport design only **after provider
adoption and explicit downstream synchronization**. It does not change the
NSE-B or FD-FC-PGRH mathematical goals.

## Three channels

- NETCUP_WORK_RELAY: submit bounded immutable work requests, GET status and
  diagnostics; ceiling NETCUP_WORK_PASS, never finalization or publication.
- NETCUP_FINAL_RELAY: submit a clean exact-source finalization request to an
  independent Netcup finalizer; retrieve its authenticated envelope. No
  mutation of Last-Good, no proof-status tag.
- NETCUP_PUBLICATION: authenticate the independent finalizer's receipt,
  compare exact source/tree/toolchain/dependencies/type/axioms, verify
  archive and members, publish the original receipt.json, receipt.hmac,
  bundle.tar.gz unchanged (an Actions ZIP wrapper is allowed), mirror back
  by immutable artifact ID and digest, then evaluate promotion gates.

Do not label the relay as a compiler or certification job. All Lean and Lake
invocations are made only by persistent Netcup worker processes. A GitHub
workflow success means only transport succeeded unless its matching external
receipt separately establishes the requested evidence class.

## Compatibility and activation

Existing previously verified host: v2202607376101477840, self-hosted runner
labels [self-hosted, linux, x64, rh-spine], loopback 127.0.0.1:19433.
Existing service v0.2.0 offers GET /v1/health, POST /v1/work-passes,
GET /v1/work-passes/{id}, /result, /log. It accepts an already staged server
path and can invoke lake update/cache get on Netcup. It is a full-project
bootstrap compatibility lane, NOT the proposed incremental API.

The dormant relay template and script target that existing work API. They
allow an explicitly approved pinned packet only, check the running machine,
policy and request pins, and preserve returned state/result/log. They do not
start Lean, update dependencies, invoke Docker, or mutate Last-Good. The
script rejects an unactivated configuration. Do not confuse its future
successful execution with an immutable final receipt.

Next-generation API (not deployed):
POST /v1/work, GET /v1/work/{id}, GET /v1/work/{id}/diagnostics,
POST /v1/restore, POST /v1/finalize, GET /v1/receipt/{id},
GET /v1/brick/{digest}. Use version negotiation/explicit capabilities;
no fallback from incremental work to full-project builds silently.

## Incremental request invariants

Each request binds project/repository, spine, branch, target module, exact
source commit and tree, workspace profile and base/Last-Good digest,
canonical parent-brick digests, pinned toolchain, complete dependency
manifest digest, bounded relative .lean file overlay and payload hash.
The immutable request ID is idempotent; different payload for same ID fails.
The runner cannot supply commands, arbitrary source paths, arbitrary Lake
configuration, executable files, or credentials.

The trusted service enforces registered project profiles and runs in a
restricted worker isolated from runner credentials, other project workspaces
and the final receipt signing key. Lean elaboration may run code; accepting
only .lean files is not a sandbox. Dependency and parent-brick mounts are
read-only. One writer per workspace, staged candidate output, atomic
Last-Good replacement only after successful work and verified base revision.
Restore selects an exact stored Last-Good digest; no deletion of published
bricks. Finalize cannot sign a mutable work pass.

Calibration records batch size (25, 50, 100), accepted lines, queue time,
compiler time, repair time, and failure/repair count. Compare
accepted lines / (relay + queue + compilation + repair seconds) over matched
tasks. No assumed optimum. Start 50 lines; a coherent declaration can exceed
a nominal batch size rather than split an invalid syntax fragment.

## Persistent mailbox (proposed)

A private data-only repository, scoped GitHub App credential held only by
Netcup, immutable request and result records, no push Actions triggers.
The consumer polls for exact authorized commits, verifies schema/digest,
deduplicates request IDs, uses the same allowlisted Netcup API, and posts
immutable responses. Untrusted branches/PRs are not executable input.
Only the approved scoped service may write result records. Mailbox requests
cannot access signing keys, run shell or change deployment. The consumer
must survive reboot and expose a health/queue heartbeat; do not deploy
until authenticated trust and storage policies have been established.

## First test

TEST000001 belongs to FD-FC-PGRH, not NSE-B. It is a conditional Spine test
over the exact upstream Statements module at
CocoSgt/riemann-hypothesis-lean@7cbf7a0c32fca1badf05931879a37c3f8a2b03b4.
Do not import Main or use the earlier zeta-only RightZeroFree witness.
The project top branch at 3fd7ad98eba140d63c76cbb7a351477605deddbb is
architecture-only; the retained test payload is an overlay, not a final
source commit. Independent bridge admission and the published witness
remain separate. A successful conditional integration test does not
freeze BR000001, BR000002 or seal the Spine.

Provider adoption, live relay health, actual cache/profile compatibility,
incremental server implementation, exact-source finalizer, Docker capability,
receipt signing and publication/mirror integration are distinct pending gates.
