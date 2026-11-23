# WARMBASE for the self-contained no-admission PNT spine

`WARMBASE` is the branch-local external-verifier architecture used here:

1. **Pinned compiler and dependency graph.** `lean-toolchain`, `lakefile.toml`,
   `SOURCE_PIN.json`, and the frontier manifest determine a SHA-256 cache key.
2. **Persistent dependency base.** The resolved package graph and compiled
   dependency objects live under `$HOME/.cache/rh-spine-verifier/deps/<key>`.
3. **Warmed expensive frontier.** The pinned published-RH modules listed in
   `FRONTIER.txt` are compiled once per key and retained with the dependency
   base.
4. **Per-channel last-good project state.** The successful local `.lake/build`
   state is retained under the branch channel
   `no-admission-published-pnt`.
5. **Candidate delta build.** Each candidate receives a copy/reflink of the
   last-good state, so Lake rebuilds only the changed modules and their
   dependents.
6. **Transactional promotion.** Promotion occurs only after the no-admission
   spine compiles, its exact endpoint surface compiles, and the standard-only
   transitive axiom gate passes. Any failed or interrupted candidate delta is
   deleted; the previous last-good state remains authoritative.

## Self-contained boundary

All WARMBASE scripts, the frontier manifest, the workflow, and status metadata
are committed on this branch. No script is imported from another branch.

The shared cache contains only generated compiler/dependency state. The proof
source remains the exact checked-out branch revision, and the workflow verifies
all indexed source blob identities before compilation.

## Evidence discipline

WARMBASE changes build reuse only. It does not promote any theorem status by
itself. A theorem becomes A-tier only from a matching authorized external
compile, exact-type audit, and transitive axiom audit.

No Lean, Lake, or kernel execution is performed locally by the assistant.
