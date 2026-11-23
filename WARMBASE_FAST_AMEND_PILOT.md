# WARMBASE fast-amend pilot

Branch: `ci/warmbase-v2-fast-amend-pilot`

Historical source-matched seed:

- revision `676f565740c29d9a97c67340bf37289fe33b77b6`
- run `45164032347`
- runner `rh-spine-main`
- Lean `4.33.1`

This pilot preserves the mathematical target and tests verifier staging only.
It does not claim a new bridge or unconditional RH result.

## Container obstruction

External run `45265173599` established that Docker 29.6.1 is installed but the
runner account `ghrunner` is not in group `docker`; `/var/run/docker.sock` is
`root:docker 0660`. No rootless Docker or Podman engine is installed, and
passwordless sudo is unavailable. The container candidate remains in
`transaction-fast.py` and is not silently treated as verified.

Until the host permission is corrected, timing experiments use the explicitly
labelled `PERSISTENT_AUTHORIZED_EXTERNAL_HOST_INSTANCE` mode. This remains an
authorized external CI verification path, but `container_compliant=false` is
recorded in every receipt and Last-Good record.

## Changes under test

1. `Local_spine.Core` imports only
   `Mathlib.NumberTheory.LSeries.RiemannZeta`, the pinned module defining
   `_root_.RiemannHypothesis`, rather than the heavy published formalism root.
2. The existing 9.7 GB dependency tree is reused by a stable symlink rather
   than copied into each branch workspace.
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
- Failed states retain the source, valid project objects, compiler logs, and
  structured diagnostics, but never advance Last-Good.
- No local Lean execution is permitted or performed.

## Measured results

### Initial optimized promotion

Run `45265887457`, revision
`7f6fd734425a4c9c2dc57774270899261f8186f7`:

- persistent-instance bootstrap: `0.122 s`
- changed `Local_spine.Core`: `15.182 s`
- integrated `Local_spine`: `8.381 s`
- exact type and transitive axiom audit: `3.579 s`
- total verifier transaction: `27.430 s`
- result: `PASS`
- Last-Good promoted: yes

### One-line fast amendment

Run `45266052554`, revision
`73dc7fcbfee5439902cfac3b8baddcffbda81cb9`:

- instance reused: yes
- changed module: `Local_spine.ConditionalEndpoints`
- changed-module compilation: `4.135 s`
- total verifier transaction: `4.268 s`
- result: `FAST_PASS`
- Last-Good promoted: no

The next run promotes the same one-line Lean amendment through the integrated
root and axiom audit, measuring the hot promotion path.
