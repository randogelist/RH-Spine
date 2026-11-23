# RH-Spine — Published Window Direct v1

Self-contained no-admission proof-spine branch.

## Active chain

\[
P_0 \longrightarrow P_1 \longrightarrow P_2 \longrightarrow P_3
\]

- `P₀` — `PublishedWindowSpine.SourceBundle`
- `P₁` — `PublishedWindowSpine.ZetaWindowGain`
- `P₂` — `PublishedWindowSpine.RightHalfPlaneZeroFree`
- `P₃` — literal Mathlib `_root_.RiemannHypothesis`

The unconditional entry candidate is:

```lean
PublishedWindowSpine.publishedSourceBundle : SourceBundle
```

The three Bridge candidates are:

```lean
sourceBundle_to_zetaWindowGain :
  SourceBundle → ZetaWindowGain

zetaWindowGain_to_rightHalfPlaneZeroFree :
  ZetaWindowGain → RightHalfPlaneZeroFree

rightHalfPlaneZeroFree_to_rh :
  RightHalfPlaneZeroFree → _root_.RiemannHypothesis
```

## Self-contained rule

The active library is `PublishedWindowSpine`. It imports only the exact pinned
published dependency and branch-local modules. It does **not** import the local
`PNTCertificate` extraction, the old `Spine` admission surface, or a published
final RH declaration.

Inherited files outside `PublishedWindowSpine/` are reference material only and
are not part of the active build root.

## Current status

- Identity index: complete for the selected chain
- B-tier spine: assembled
- Conditional Lean harness: prepared
- Source producer: prepared
- B0/B1/B2: prepared
- External compilation/audit: not yet run
- Spine sealed: no

Prepared source is not A-tier. No local Lean, Lake, or kernel execution is
permitted.

## Files

- `BRANCH_SCOPE.txt`
- `PUBLISHED_WINDOW_IDENTITY_INDEX.txt`
- `PUBLISHED_WINDOW_SPINE_B_TIER.txt`
- `PUBLISHED_WINDOW_SPINE_STATUS.txt`
- `SOURCE_CUT_MANIFEST.json`
- `PublishedWindowSpine/`
- `PublishedWindowSpine.lean`

The workflow `.github/workflows/published-window-spine.yml` is manual-only until
we explicitly begin external closure of the new spine.
