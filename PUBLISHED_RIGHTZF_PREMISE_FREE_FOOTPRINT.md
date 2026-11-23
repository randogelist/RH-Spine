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

## Integration architecture

The HVR branch should still consume only the proposition `RightZeroFree`. The full published dependency graph should remain isolated in a pinned provider environment. The final seal composes:

```lean
publishedRightZeroFree
nativeRH_of_rightZeroFree_via_hvr
```

This keeps the local HVR development small, although the final transitive trust and verification boundary necessarily includes the full published provider closure.

## Verification status

- Static transitive source closure: measured externally.
- Premise-free source cutout: committed.
- Matching cached compile and exact-type/axiom print: submitted to Netcup external CI.
- A-tier promotion: not claimed until that external compile and axiom audit pass.
