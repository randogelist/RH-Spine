# Premise-free published `RightZeroFree` cutout

Pinned provider:

```text
leanprover-community/riemann-hypothesis
58afe6f4b8167e8945f7c82954b0fc477541f9d0
Lean 4.33.1
```

## Closed theorem

```lean
theorem RHSpine.PublishedProvider.publishedRightZeroFree :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 :=
  UpperTheory.zeta_ne_zero_of_everyCharacter
    UpperTheory.FinalTheorems.everyCharacter
```

The theorem has no displayed premise and does not invoke the published RH theorem. It uses the published closed `EveryCharacter` result and the published specialization from that result to zeta right-half-plane nonvanishing.

## External cached compilation and axiom audit

Authorized Netcup self-hosted run:

```text
workflow run: 45289836405
job:          138095459895
branch SHA:   0df1fa38c0159b426953136f521cf2574966c41e
artifact:     14878153658
artifact sha: 239cc925331a72d1aaa901e6ac9501a41bd8fb9befa7b17f52ecf4921187d652
result:       SUCCESS
```

Exact printed type:

```lean
theorem RHSpine.PublishedProvider.publishedRightZeroFree :
  ∀ (s : ℂ), 1 / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0
```

Transitive theorem axiom audit:

```text
[propext, Classical.choice, Quot.sound]
```

No project research axiom or unresolved mathematical premise appears in the endpoint type or transitive axiom print.

Under this project's authorized cached-only verification policy, the endpoint is therefore externally compiled, exact-type audited, and transitive-axiom audited. This receipt is not being represented as an independent clean rebuild of all 164,000+ upstream modules.

## Measured Netcup runtime and memory

Environment:

```text
8 logical CPUs
15 GiB RAM
0 swap
Lean 4.33.1
```

| Phase | Wall time | Peak RSS | Result |
|---|---:|---:|---|
| Restore Mathlib + published project cache | 792.679 s = **13m 12.7s** | 1,178,308 KiB ≈ **1.12 GiB** | PASS |
| Elaborate/check the 23-line cutout | 3,740.556 s = **62m 20.6s** | 10,360,664 KiB ≈ **9.88 GiB** | PASS |
| Combined measured phases | **75m 33.2s** | dominated by cutout | PASS |

The complete workflow, including checkout and artifact upload, ran for approximately 75m 56s.

The cutout phase was strongly I/O/page-fault dominated:

```text
child user CPU:       49.77 s
child system CPU:     567.20 s
major page faults:    12,027,904
voluntary switches:   12,337,975
```

This is consistent with loading the nearly complete transitive Lean environment rather than proving a difficult new local theorem.

## Materialized provider footprint

| Object | Measured size/count |
|---|---:|
| Dependency packages | 7,593,997,814 bytes ≈ **7.07 GiB** |
| Published project `.lake/build` | 95,368,188,029 bytes ≈ **88.82 GiB** |
| Mathlib build outputs | 6,558,254,161 bytes ≈ **6.11 GiB** |
| Whole persistent provider tree, live `du` | approximately **105 GiB** |
| Published project `.olean` files | **164,464** |
| Mathlib `.olean` files | **8,322** |

A live inspection during elaboration observed the Lean process at about 5.6 GB RSS after 37 minutes; the final measured maximum was about 9.88 GiB.

## Exact static transitive source closure

Measured on the Netcup self-hosted runner from the exact pinned published revision:

| Metric | Premise-free closure | Full published source | Fraction |
|---|---:|---:|---:|
| Lean modules | 164,457 | 164,465 | 99.9951% |
| Source bytes | 978,055,531 | 978,068,731 | 99.9987% |
| Source lines | 16,583,552 | 16,583,831 | 99.9983% |
| Import edges traversed | 843,851 | — | — |

The cutout file itself is only 23 lines and 737 bytes.

Top-level module counts in the closure:

| Family | Modules |
|---|---:|
| `Development` | 131,242 |
| `Formalism` | 18,246 |
| `GroundTheory` | 8,499 |
| `ReciprocityTheory` | 3,844 |
| `CompanionTheory` | 2,027 |
| `PositivityTheory` | 426 |
| `Lemmata` | 167 |
| `BuildAid` | 5 |
| cutout | 1 |

The largest included subfamilies are:

- `Development/AbelianVarietyTheory/Proofs`: 85,753 modules
- `Development/AutomorphicSpectrum/Proofs`: 14,255
- `Development/AutomorphicArithmetic/AutomorphicVarieties`: 7,947
- `GroundTheory/HeightsAndTheta/Heights`: 6,348
- `Development/AutomorphicArithmetic/Foundations`: 4,413
- `Development/WeilBound/CoreStatements`: 3,746
- `Formalism/PeriodIntegrals/UnitaryGroupMassFormula`: 3,610
- `Development/AutomorphicArithmetic/ThetaCorrespondence`: 3,198

## Interpretation

There are two distinct cutouts:

1. The conditional extractor

   ```lean
   ZetaWindowGain → RightZeroFree
   ```

   has a measured 755-module project closure.

2. The premise-free provider

   ```lean
   publishedRightZeroFree : RightZeroFree
   ```

   must also construct the published upstream input. With the existing closed `EveryCharacter` constructor, its transitive source closure is essentially the entire published formalization.

Therefore the front-level interface is minimal, but the presently available premise-free backstream is not physically small.

The runtime measurement sharpens this conclusion: even with all upstream `.olean`s available, a fresh one-shot Lean process spends about one hour loading/checking the transitive environment before printing the tiny endpoint. The provider should therefore be retained as a persistent, prewarmed Lean service or frozen provider image rather than reinstantiated for each micro-bridge.

## Integration architecture

The HVR branch should consume only the proposition `RightZeroFree`. The full published dependency graph remains isolated in the pinned provider environment. The final seal composes:

```lean
publishedRightZeroFree
nativeRH_of_rightZeroFree_via_hvr
```

This keeps local HVR development small, although the final transitive trust and verification boundary includes the full published provider closure.

## Evidence status

```text
PREMISE_FREE_SOURCE:              PRESENT
MATCHING_EXTERNAL_CACHED_COMPILE: PASS
EXACT_TYPE_AUDIT:                PASS
TRANSITIVE_AXIOM_AUDIT:          PASS
UNRESOLVED_ENDPOINT_PREMISE:      NONE
ENDPOINT_STATUS:                  A_TIER_UNCONDITIONAL_CACHED
```

The next integration task is not to reprove this provider. It is to compile and audit the exact downstream bridge

```lean
RightZeroFree → BernsteinPositive actualNormalizedMoment
```

and then seal it with the already audited HVR measure–resolvent suffix.
