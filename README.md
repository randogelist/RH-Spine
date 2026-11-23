# RH-Spine

Minimal admission-facing facade for the sealed Riemann Hypothesis proof spine.

## Active top level

The active top-level contract is now only

[
oxed{	exttt{AdmissionAnchor} longrightarrow _root_.	exttt{RiemannHypothesis}}
]

The complete internal spine

[
A_0 	o A_1 	o A_2 	o A_3 	o RH
]

has been externally audited, sealed, frozen, and archived. It is no longer part
of the active top-level research surface.

## Seal receipt

Frozen seal branch:

`seal/RH-SPINE_SEALED`

Audited revision:

`f33e33af1087297b7b2c797f2ddb92a8a2df608b`

External netcup audit:

- run `45136037762`
- job `137562421734`
- artifact `14799284191`
- artifact digest `sha256:a276bea934628ce11bcc2cdfdfd070dcce73364a361ba744a38d54501d45532a`

Exact root theorem:

`RHSpine.rh_of_admission_anchor : AdmissionAnchor -> RiemannHypothesis`

Axioms:

`[propext, Classical.choice, Quot.sound]`

Therefore the original four-Bridge spine is **SEALED**.

## Active phase

`ADMISSION_CERTIFICATION`

The remaining objective is independent of the sealed proof:

[
exists w,quad check(w)=true
]

with checker soundness

[
check(w)=true 	o AdmissionAnchor.
]

No witness is admitted yet.

## Archive

The completed expanded top-level repository state is preserved at:

`archive/expanded-spine-sealed-v1`

All individual frozen Bridge branches and downstream merge branches are also
retained. See `ARCHIVE_POINTERS.txt`.

## Evidence discipline

No local Lean/Lake/kernel execution. The seal was verified on the external
netcup `rh-spine-main` runner.
