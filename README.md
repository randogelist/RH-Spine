# RH-Spine

Thin repository for the Riemann Hypothesis **Proof Spine**.

## Structural role

This repository is intentionally limited to:

- metadata and status,
- semantic Spine Node definitions,
- the conditional top-level harness,
- source/evidence pins.

Active Bridge research and certificate payloads do **not** belong on `main`.

## Canonical B-tier spine

[
A_0 \to A_1 \to A_2 \to A_3 \to A_4
]

- `A₀` — **AdmissionAnchor**: diagonal integer critical windows.
- `A₁` — **CofinalCriticalRieszWindows**.
- `A₂` — **AllThetaZetaZeroFree**.
- `A₃` — **RightHalfPlaneZeroFree**.
- `A₄` — literal Mathlib `_root_.RiemannHypothesis`.

There are `X = 4` Bridges. Admission Reach is therefore `Y/4`.

## Current phase

- Structural phase: `SPINE_CONSTRUCTION`
- Main Goal 1 B-tier: **achieved**
- Conditional formal closure: **prepared, not externally verified**
- Spine sealed: **no**
- `!=!`: **not emitted**
- Admission phase: **not active**

## Evidence discipline

No local Lean, Lake, or kernel execution is permitted. Prepared Lean code is not A-tier.
Only source-matched authorized external CI or external native Windows verification may
promote formal status.

The manual workflow in this repository exists for future A-tier staging; it does not
run automatically on ordinary pushes.

## Branch architecture

After conditional formal closure, each Bridge is discharged independently on:

- `bridge/diagonal-windows-to-cofinal-riesz`
- `bridge/cofinal-riesz-to-alltheta-zero-free`
- `bridge/alltheta-zero-free-to-rhp-zero-free`
- `bridge/rhp-zero-free-to-rh`

A Bridge may later be frozen as `<name>_UNCONDITIONAL` only after exact source-matched
external compilation, endpoint-type audit, transitive axiom audit, and removal of all
unresolved mathematical premises.

A final `seal/<SPINE_NAME>` integration branch is required before `SPINE_SEALED` and
the signal `!=!`.

## Sources

Published RH source is pinned in `SOURCE_PIN.json`.
The Admission Anchor semantics are copied from the source-only
`PNTCertificate.DiagonalIntegerWindows` extraction at its exact pinned revision.
