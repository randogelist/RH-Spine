# WARMBASE v2 — persistent branch verifier pilot

STATUS: PREPARED; external Docker capability and two-job recovery required.
Scope: ci/warmbase-v2-solobolo-pilot, derived from research/solobolo-residual-spine.
Historical bootstrap: 676f565740c29d9a97c67340bf37289fe33b77b6, successful run 45164032347, job 137656288806.
The pilot retains the conditional SOLOBOLO kernel; it does not claim RH or close
a new mathematical bridge. No existing research branch or main is modified.

## Contract

One branch maps to one named long-lived Docker container on the designated
rh-spine-main external runner. Identity includes repository, exact branch,
container ID, runtime image ID, pinned manifest and dependency revisions.
CI is a source-revision instruction, not the container lifecycle. The host
copies the old source-matched Last-Good and dependency state into an isolated
persistent workspace, then transfers later Git deltas using local fetch and
detached exact-SHA checkout. The old shared cache is not mounted writable.
Docker runtime uses a read-only root filesystem and toolchain, no network,
no privileged mode, no socket and no GitHub credentials. Existing host Docker
permission is required; no sudo or host Lean fallback.

On ordinary failure, emit WARMBASE_RECEIPT JSON with source, container ID,
stage, raw exit code, protocol status, compiler text and location when
available. Keep logs and partial build state. Do not promote Last-Good.
On success, verify the exact conditional theorem type and transitive axiom
set before snapshotting compiled project objects and advancing Last-Good.
Native admissions are measured against the historically audited bootstrap
or the container's latest successful SHA; limit remains 100 lines.
No backwards checkout, automatic container replacement, or concurrent writer.
Compiler error diagnostics are not proof evidence. Lake must revalidate traces;
copying a seed is not proof of a cache hit.

## Initial two-job recovery test

The first qualifying push (or a manual workflow dispatch with smoke=true)
runs the historical Local_spine build and exact audit, then compiles an
intentionally ill-typed private probe: example : True := (0 : Nat).
The probe is under .lake, not admitted mathematical source. A recognized
type error is expected and recorded as EXPECTED_PROBE_FAILURE (raw exit
nonzero; test step succeeds only to schedule recovery). No Last-Good promotion.
The next GitHub job receives the precise container ID, verifies the previous
failure receipt, changes the probe to True.intro and reruns the external
verification in the same container. Only a matching success promotes the
conditional kernel. Future normal pushes perform verify only. Use smoke=true
to repeat the infrastructure test. The pilot has no HTTP listener and no
language-server process reuse; module-level incremental Lake is the scope.

## Evidence and obstruction

Every transaction prints WARMBASE_RECEIPT into the job log and retains raw
stage logs and a JSON artifact, with a host-side receipt ledger. Infrastructure
failures (including missing Docker permissions, missing source-matched seed,
or a missing container) are reported explicitly and do not reset the state.
The first external run must establish actual seed reuse and timing. A green
workflow's expected negative test is not unconditional mathematical evidence.
