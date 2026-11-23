# RH-Spine

Clean admission-certification surface for the sealed Riemann Hypothesis spine.

## Active objective

The proof spine is sealed. The repository now has exactly one branch:

`main`

The sole active research frontier is

[
exists w,quad check(w)=true
]

with a sound checker theorem

[
check(w)=true 	o RHSpine.AdmissionAnchor.
]

The sealed proof then supplies

[
AdmissionAnchor 	o RiemannHypothesis.
]

## Sealed proof

Archived seal tag:

`archive-branch/seal/RH-SPINE_SEALED`

Audited revision:

`f33e33af1087297b7b2c797f2ddb92a8a2df608b`

External receipt:

- run `45136037762`
- job `137562421734`
- artifact `14799284191`
- axioms `[propext, Classical.choice, Quot.sound]`

Exact theorem:

`RHSpine.rh_of_admission_anchor : AdmissionAnchor -> RiemannHypothesis`

All former non-main branch tips are preserved as lightweight tags under
`archive-branch/<former-branch-name>`. Their exact mapping is recorded in
`BRANCH_ARCHIVE.json`.

## Active main contents

- `Spine/Nodes.lean` — exact Admission Anchor.
- `Spine/TopLevel.lean` — sealed top-level contract type.
- `Spine/EndpointTypes.lean` — minimal compile surface.
- `ADMISSION_TARGET.txt` — current certification target.
- `evidence/SPINE_SEAL_A_TIER.txt` — immutable seal receipt.
- `ARCHIVE_POINTERS.txt` / `BRANCH_ARCHIVE.json` — archive provenance.
- metadata + source/toolchain pins + admission CI.

No bridge branch, downstream branch, seal branch, runner-bootstrap payload, or
old B-tier research branch remains active.

## Verification discipline

No local Lean/Lake/kernel execution. New admission claims require the authorized
external verifier.
