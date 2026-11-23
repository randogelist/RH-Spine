# W9 sparse-mass admission extraction

This branch isolates the pieces identified from the two Small-Riemann repositories
for the current admission research.

Nothing under this directory is imported by `Spine.lean`. The sealed RH-Spine
proof remains untouched.

## Verified extracted core

The `verified/` tree is copied from:

- repository: `randogelist/Smoll-Reemanian`
- revision: `d8004021983f45e22c4f1cc45e0bee8e8e665780`
- source tree: `10c1c769bf4f8cfc9d010fdfeb683b89616e1b52`
- external Lean run: `45016846802`
- Lean: `4.33.0`
- Mathlib: `db584cd6d46c92f209a44c0f1c829460d327499d`

These files contain the exact W9 seed, Bernstein monotonicity and subexponential
closure, finite spectral snapshot identities, and the rational row/mass packet
soundness machinery.

## Later candidate source

The `candidates/` tree contains useful later source kept in a separate evidence
class:

- `StrongPNTDualWindowFit.lean` from current Smoll head
  `9dd27dc04d3ab7d256d41f0c5cee5dcee14dbde4`.
- `RadiusThreeConstantRoute.lean` from `SMOL-REEMANIAN` main
  `6ff6129bd3f7d7e7d4ba5392c480bdd0e5cda312`.

They are useful for refinement, but are not promoted to the verified d800 core.

## Refined B-tier target

Let

[
V(N)=operatorname{actualVariation}(N),qquad
N_k=9cdot4^k,qquad
E_k=3cdot2^k.
]

Seek one fixed rational (Bge1) such that for every (k) there are a
`RationalMassPacket C` and finite canonical snapshot `s` with

- (N_kle C.base.degree),
- `C.check = true`,
- certified lower included mass,
- `C.base.NominalSound s`,
- (C.base.targetle B^{E_k}).

The existing packet theorem then gives

[
V(C.base.degree)le C.base.target.
]

Monotonicity fills the gaps and yields an (exp(O(sqrt N))) upper bound,
hence `Subexponential actualVariation`, hence literal Mathlib RH through the
existing HVR closure.

This is still a semantic infinite schedule. The first open admission edge is a
finite generator/checker whose soundness proves that universal sparse schedule.

No local Lean/Lake/kernel execution was performed.
