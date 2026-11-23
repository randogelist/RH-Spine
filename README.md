# RH-Spine

Thin repository for the Riemann Hypothesis **Proof Spine**.

## Structural role

\`main\` is intentionally limited to metadata, semantic Spine Node definitions,
the conditional top-level harness, source pins, and status. Active Bridge research
and certificate payloads do **not** belong on \`main\`.

## Canonical B-tier spine

\[
A_0 \to A_1 \to A_2 \to A_3 \to A_4
\]

- \`A₀\` — **AdmissionAnchor**: diagonal integer critical windows.
- \`A₁\` — **CofinalCriticalRieszWindows**.
- \`A₂\` — **AllThetaZetaZeroFree**.
- \`A₃\` — **RightHalfPlaneZeroFree**.
- \`A₄\` — literal Mathlib \`_root_.RiemannHypothesis\`.

There are \`X = 4\` Bridges. Admission Reach is therefore \`Y/4\`.

## Current phase

- Structural phase: \`SPINE_CONSTRUCTION\`
- Main Goal 1 B-tier: **achieved**
- Conditional formal closure: **prepared, not externally verified**
- Spine sealed: **no**
- \`!=!\`: **not emitted**
- Admission phase: **not active**

## Evidence discipline

No local Lean, Lake, or kernel execution is permitted. Prepared Lean code is not
A-tier. Only source-matched authorized external CI or external native Windows
verification may promote formal status.

## Bridge branches

The four dormant Bridge branches are:

- \`bridge/diagonal-windows-to-cofinal-riesz\`
- \`bridge/cofinal-riesz-to-alltheta-zero-free\`
- \`bridge/alltheta-zero-free-to-rhp-zero-free\`
- \`bridge/rhp-zero-free-to-rh\`

A Bridge may later be frozen as \`<name>_UNCONDITIONAL\` only after exact
source-matched external compilation, endpoint-type audit, transitive axiom audit,
and removal of all unresolved mathematical premises.

A final \`seal/<SPINE_NAME>\` integration branch is required before
\`SPINE_SEALED\` and the signal \`!=!\`.

## Sources

The published RH source and the existing source-only PNT extraction are pinned in
\`SOURCE_PIN.json\`. The Admission Anchor semantics in \`Spine/Nodes.lean\` are the
same semantic predicate as the pinned \`PNTCertificate.DiagonalIntegerWindows\`
definition; this repository does not import a certificate checker.
