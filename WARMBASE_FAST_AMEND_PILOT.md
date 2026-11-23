# WARMBASE fast-amend pilot

Branch: `ci/warmbase-v2-fast-amend-pilot`

Historical source-matched seed:

- revision `676f565740c29d9a97c67340bf37289fe33b77b6`
- run `45164032347`
- runner `rh-spine-main`
- Lean `4.33.1`

This pilot preserves the mathematical target and tests verifier staging only.
It does not claim a new bridge or unconditional RH result.

## Changes under test

1. `Local_spine.Core` imports only
   `Mathlib.NumberTheory.LSeries.RiemannZeta`, the pinned module defining
   `_root_.RiemannHypothesis`, rather than the heavy published formalism root.
2. The 9.7 GB dependency tree is mounted read-only into the persistent branch
   container instead of copied into each branch workspace.
3. The previous successful 36 MB project build seeds the branch-local writable
   `.lake/build` directory.
4. Changed project modules compile before the integrated `Local_spine` root.
   Lean failures therefore return before the full audit.
5. A `[fast]` commit compiles only changed project modules and returns
   `PREPARED_CHANGED_MODULES`; it cannot promote Last-Good or A-tier evidence.
6. Ordinary commits perform the integrated build, exact endpoint check,
   transitive axiom audit, and then promote a source-matched Last-Good snapshot.
7. The deliberate failure/recovery smoke cycle is no longer run automatically.

## Evidence discipline

- `FAST_PASS` is diagnostic/prepared evidence only.
- `PASS` requires the integrated root, exact type surface, and expected
  transitive axiom set `[propext, Classical.choice, Quot.sound]`.
- Failed states retain the container, source, valid project objects, compiler
  logs, and structured diagnostics, but never advance Last-Good.
- No host Lean fallback is permitted.

## Benchmark sequence

1. Promote this import/frontier optimization and record bootstrap timings.
2. Submit a one-line `[fast]` amendment and record changed-module latency.
3. Submit a promotion commit and record the full hot audit latency.
