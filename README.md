# RH-Spine

Thin repository for the Riemann Hypothesis **Proof Spine**.

## Structural role

`main` contains only metadata, semantic Spine Node definitions, the conditional
top-level harness, source pins, and status. Active Bridge research and certificate
payloads do **not** belong on `main`.

## Canonical spine

[
A_0 \to A_1 \to A_2 \to A_3 \to A_4
]

- `A₀` — **AdmissionAnchor**: diagonal integer critical windows.
- `A₁` — **CofinalCriticalRieszWindows**.
- `A₂` — **AllThetaZetaZeroFree**: actual zeta nonvanishing above every `θ>1/2`.
- `A₃` — **RightHalfPlaneZeroFree**.
- `A₄` — literal Mathlib `_root_.RiemannHypothesis`.

There are `X = 4` Bridges. Admission Reach is therefore `Y/4`.

The published Landau/family implementation is deliberately not a Spine Node:
it belongs inside Bridge `A₁ -> A₂`.

## Evidence discipline

No local Lean, Lake, or kernel execution is permitted. Prepared Lean code is not
A-tier. Only source-matched authorized external CI or external native Windows
verification may promote formal status.

The dedicated `rh-spine-main` netcup runner verifies Main Goal 1. Each Bridge
branch has its own runner label.

## Bridge branches

- `bridge/diagonal-windows-to-cofinal-riesz`
- `bridge/cofinal-riesz-to-alltheta-zero-free`
- `bridge/alltheta-zero-free-to-rhp-zero-free`
- `bridge/rhp-zero-free-to-rh`

A Bridge may be frozen as `<name>_UNCONDITIONAL` only after exact
source-matched external compilation, exact endpoint audit, transitive axiom
audit, and removal of all unresolved mathematical premises.

A final `seal/<SPINE_NAME>` integration branch is required before
`SPINE_SEALED` and the signal `!=!`.

## Admission

The future checker proves only

`check(w)=true -> AdmissionAnchor`.

The witness representation is independent of the downstream proof spine.
