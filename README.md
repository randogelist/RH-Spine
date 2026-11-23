# RH-Spine

Thin repository for the Riemann Hypothesis **Proof Spine**.

## Canonical spine

[
A_0 \to A_1 \to A_2 \to A_3 \to A_4
]

- `A₀` — **AdmissionAnchor**
- `A₁` — **CofinalCriticalRieszWindows**
- `A₂` — **AllThetaZetaZeroFree**
- `A₃` — **RightHalfPlaneZeroFree**
- `A₄` — literal Mathlib `_root_.RiemannHypothesis`

There are `X=4` Bridges; Admission Reach is `Y/4`.

## Main Goal 1 — closed

The conditional top-level harness was externally compiled on the dedicated
netcup `rh-spine-main` runner at revision
`6dfeae6864e0e69d0db00ed7c58208165bb04254`, run `45130614840`.

Exact audited theorem:

`(A0->A1)->(A1->A2)->(A2->A3)->(A3->A4)->A0->A4`

Axiom audit:

`[propext, Classical.choice, Quot.sound]`

Therefore **CONDITIONAL_FORMAL_CLOSURE is achieved**.

This does not prove any Bridge and does not seal the Spine.

## Current structural phase

`BRIDGE_DISCHARGE`

Bridge branches:

- `bridge/diagonal-windows-to-cofinal-riesz`
- `bridge/cofinal-riesz-to-alltheta-zero-free`
- `bridge/alltheta-zero-free-to-rhp-zero-free`
- `bridge/rhp-zero-free-to-rh`

Each Bridge must independently reach exact type `A_i -> A_(i+1)`, source-matched
external compilation, exact endpoint audit, transitive axiom audit, and no
unresolved mathematical premise before freezing as `<name>_UNCONDITIONAL`.

Only after all frozen Bridges are integrated and audited on `seal/<SPINE_NAME>`
may `SPINE_SEALED` and `!=!` be emitted.

## Bridge discharge status

- `B0: A0 -> A1` — **FROZEN_UNCONDITIONAL**
- `B1: A1 -> A2` — **FROZEN_UNCONDITIONAL**
- `B2: A2 -> A3` — **FROZEN_UNCONDITIONAL**
- `B3: A3 -> A4` — **FROZEN_UNCONDITIONAL**

Bridge closure: **4/4**. All four Bridges are individually frozen unconditional. The final integrated seal audit remains pending.

Bridge 1 was externally verified on `rh-spine-b1` at revision
`6bbd5527482cdf7c802622417d4bf631b78292a5`, run `45133565886`, with exact
type `CofinalCriticalRieszWindows -> AllThetaZetaZeroFree` and axioms
`[propext, Classical.choice, Quot.sound]`.

Bridge 0 was externally verified on `rh-spine-b0` at revision
`bac0d1f79a3685f3f9f62fe40e415f07e902c492`, run `45135265299`, with exact
type `AdmissionAnchor -> CofinalCriticalRieszWindows` and axioms
`[propext, Classical.choice, Quot.sound]`.

Because independent Bridge receipts are not by themselves an integrated proof,
`SPINE_SEALED` remains false until `seal/RH-SPINE` pins the four frozen
revisions and passes combined compilation/type/axiom audit.

## Evidence discipline

No local Lean/Lake/kernel execution. Prepared code is never A-tier.
The recorded Main Goal 1 receipt is in
`evidence/MAIN_CONDITIONAL_CLOSURE_A_TIER.txt`.
