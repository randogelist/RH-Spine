# Netcup cached-module work mode — optimization decision candidate

Measured: ROOTLESS_READ_ONLY_BIND_CAPABILITY_PASS, run 45537635582, job 138948051367.
The registered non-root runner (UID 1001) created private user, mount and
network namespaces; attached the actual Mathlib compiled-library directory
read-only; rejected a write against a synthetic read-only fixture; read the
existing Mathlib.olean; wrote fresh output; and released the child mounts
without exposing them in the parent namespace. No Lean/Lake, package install,
root elevation, or cache modification was performed.

The existing service v0.2 derives its package-cache key from the project
lean-toolchain and lakefile bytes, and always runs lake update. For small
trusted source batches use a distinct explicit cached-only operation instead:

- dependency profile identity = exact compiler/sysroot and full dependency
  manifest/revision/build provenance plus platform; independent of source
  batch or project lakefile name;
- immutable profile pins, selected package build paths and isolated project
  namespace; no old provider Main or mismatched Statements.olean;
- direct installed Lean binary, no Lake update/build/cache get in ordinary
  cached-only requests; reject mismatch, never silently bootstrap;
- fresh candidate output and source/parent-binary digests; compile Statements
  once, then changed ConditionalSpine and affected dependents; retain verified
  Last-Good, only commit candidate on actual matching success;
- return exact source hashes, compiled-member inventory and diagnostics;
  record relay/queue/compiler/repair times separately for 25/50/100-line
  calibration. Run audit at selected checkpoints; audit does not imply final
  certification;
- validate complete filesystem and credential isolation before accepting
  source. Prefer trusted distribution rootless sandbox tooling; do not
  equate a bind-mount test with full confinement. A same-UID broker and runner
  are not independently trusted; keep signing keys outside that account.
  Only reviewed fixed trusted work payloads within the approved profile.
- implement as a versioned explicit cached-mode extension or parallel test
  lane to the persistent service, retain existing v0.2 for explicit bootstrap.
  Do not replace an active service or alter caches while work is in flight.

The first target remains TEST000001 conditional Spine under the exact
Statements proposition. All nine dependency Git revisions already match.
The provider v1.1.0 relay proposal and exact downstream Sync Workflow remain
pending; no change to proof goals, canonical provider or evidence rules.
Finalization/publication still require the independent exact-source final
receipt and unchanged authenticated archive. No work pass exists.
