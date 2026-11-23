# RH-Spine

Clean admission-certification surface for the sealed Riemann Hypothesis spine.

## Active objective

The proof spine is sealed. Main now has exactly one research frontier:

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

Frozen seal branch: seal/RH-SPINE_SEALED

Audited revision: f33e33af1087297b7b2c797f2ddb92a8a2df608b

External receipt:
- run 45136037762
- job 137562421734
- artifact 14799284191
- axioms [propext, Classical.choice, Quot.sound]

Exact theorem:
RHSpine.rh_of_admission_anchor : AdmissionAnchor -> RiemannHypothesis

The expanded internal proof is archived and must not be modified by admission work.

## Active main contents

- Spine/Nodes.lean — exact Admission Anchor.
- Spine/TopLevel.lean — sealed top-level contract type.
- Spine/EndpointTypes.lean — minimal compile surface.
- ADMISSION_TARGET.txt — current certification target.
- evidence/SPINE_SEAL_A_TIER.txt — immutable seal receipt.
- ARCHIVE_POINTERS.txt — frozen/archive provenance.
- metadata + source/toolchain pins + admission CI.

No bridge research, downstream merge implementation, old B-tier proof narrative,
runner bootstrap script, or server metadata lives on active main.

## Verification discipline

No local Lean/Lake/kernel execution. New admission claims require the authorized
external verifier.
