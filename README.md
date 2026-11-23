# RH-Spine

Canonical structural proof-routing surface for the Riemann Hypothesis project.

## Analytical design maps

- [`STRICT_UNCONDITIONAL_FRONTIERS.md`](STRICT_UNCONDITIONAL_FRONTIERS.md) — strict audited identity blocks and the smallest actual-Ξ adapters still missing between them. This is the primary frontier-statement page.
- [`UPSTREAM_ANALYTICAL_MAP.md`](UPSTREAM_ANALYTICAL_MAP.md) — human-facing mathematical map of the PNT, Native Möbius, HVR, GP/BKQR, and finite-admission producers: what is already built, the first open obstruction, and the downstream RH socket each route feeds.
- [`FRONTLEVEL_ENDPOINT_INDEX.md`](FRONTLEVEL_ENDPOINT_INDEX.md) — exact theorem-contract registry with evidence classes and provider pins.
- [`FRONTLEVEL_ENDPOINT_CATALOG.tsv`](FRONTLEVEL_ENDPOINT_CATALOG.tsv) — canonical machine-readable endpoint table.

The strict frontier page and analytical map are the normal research presentation. The endpoint index and TSV remain the formal integration layer.

## Active Main Spine

The active route is now witness-free:

[
S_0 \to S_1 \to S_2 \to A_0 \to _root_.RiemannHypothesis.
]

Exact nodes:

- `S0 = RHSpine.Structural.S0`
  = published literature bundle + `UpperTheory.Top.VWin`.
- `S1 = RHSpine.Structural.S1`
  = `PNTCertificate.ZetaWindowGain`.
- `S2 = RHSpine.Structural.S2`
  = `PNTCertificate.DiagonalIntegerWindows`.
- `A0 = RHSpine.AdmissionAnchor`.
- terminal = literal Mathlib `_root_.RiemannHypothesis`.

The old witness/checker route is inactive and retained only for provenance.

## Prepared structural bridges

- `RHSpine.Structural.s0_to_s1 : S0 -> S1`
- `RHSpine.Structural.s1_to_s2 : S1 -> S2`
- `RHSpine.Structural.s2_to_admissionAnchor : S2 -> AdmissionAnchor`

Prepared composition:

- `RHSpine.Structural.structural_prefix_to_admissionAnchor : S0 -> AdmissionAnchor`
- `RHSpine.MainSpine.conditional_spine_closure`
  has exact conditional type
  `(S0->S1)->(S1->S2)->(S2->A0)->(A0->RH)->S0->RH`.

These prefix results are prepared source candidates until matching external
compile/type/axiom audits pass.

## Frozen downstream suffix

The previously sealed suffix remains preserved:

`RHSpine.rh_of_admission_anchor : AdmissionAnchor -> RiemannHypothesis`

Historical receipt:

- audited revision `f33e33af1087297b7b2c797f2ddb92a8a2df608b`
- run `45136037762`
- job `137562421734`
- artifact `14799284191`
- axioms `[propext, Classical.choice, Quot.sound]`
- unresolved mathematical premises: none

This is a frozen suffix receipt, not a seal of the enlarged structural Spine.

## Current phase

`BRIDGE_DISCHARGE`

Current bridge accounting:

- SB0 — prepared
- SB1 — prepared
- SB2 — prepared
- A0 -> RH suffix — frozen A-tier

So the enlarged current Spine is not yet sealed.

## Verification

Local Lean/Lake/kernel execution is forbidden. WARMBASE and cutout-first external
CI are the verification path. The active structural cutout is
`Cutouts/Main/StructuralSpine.lean`.
