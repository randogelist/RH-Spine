# Published `RightZeroFree` Dependency Footprint

Pinned published revision:

```text
leanprover-community/riemann-hypothesis
58afe6f4b8167e8945f7c82954b0fc477541f9d0
Lean 4.33.1
```

Measured externally on the Netcup self-hosted runner. No local Lean or Lake execution was used.

## Endpoint under study

The front-level socket is

```lean
def RightZeroFree : Prop :=
  ∀ s : ℂ,
    (1 : ℝ) / 2 < s.re →
    s ≠ 1 →
    riemannZeta s ≠ 0
```

The published provider is the specialization

```lean
PNTCertificate.zeta_ne_zero_right_of_windowGain :
  PNTCertificate.ZetaWindowGain → RightZeroFree
```

The measurement cut imported only

```lean
Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG
```

and reproduced the provider theorem without importing the published direct-to-RH endpoint.

## Exact static source closure

| Metric | Minimal published cut | Full published source | Fraction |
|---|---:|---:|---:|
| Project Lean modules | 755 | 164,465 | 0.459% |
| Project source bytes | 6,079,620 | 978,069,596 | 0.622% |
| Project source lines | 128,398 | 16,583,857 | 0.774% |
| Import edges traversed | 2,072 | — | — |

The cut itself was 49 lines and 1,602 bytes.

Therefore the minimal zero-free extractor does **not** consume most of the published project tree. It consumes a nontrivial but controlled downstream slice: less than one percent of the project by files, bytes, and lines.

## Composition of the project closure

Top-level project families:

| Family | Modules |
|---|---:|
| `Formalism` | 648 |
| `Development` | 85 |
| `ReciprocityTheory` | 13 |
| `Lemmata` | 8 |
| local cut module | 1 |

Large subfamilies include:

- `Formalism/GradedWeylDivisibility/FockSpaceTableaux`: 90 modules
- `Formalism/SatakeDualWeyl/AdelicIwasawaHecke`: 74
- `Development/AutomorphicArithmetic/DedekindLFunctions`: 35
- `Formalism/HarderNarasimhan/HarderNarasimhanProofs`: 32
- `Formalism/RealPlaceAnalysis/RealPlaceTaylor`: 30
- `Formalism/HermitianLattices/HermitianLatticesProofs`: 28
- `Formalism/FrobeniusOrbits/FrobeniusOrbitsProofs`: 24
- `Development/AutomorphicArithmetic/PrimitiveCosets`: 19
- `Development/AutomorphicArithmetic/IntegralCasts`: 16
- `Development/AutomorphicArithmetic/CharacterBoxes`: 6

The closure does **not** include the large published producer-side families used to manufacture the literature input, such as the theta-correspondence/third-place construction. In particular, the measured closure contains no modules under:

```text
Development/AutomorphicArithmetic/ThetaCorrespondence
Development/AutomorphicArithmetic/AutomorphicVarieties
GroundTheory
CompanionTheory
PositivityTheory
```

This is the main architectural gain from taking `RightZeroFree` as the published input rather than importing `S₀` or rebuilding `ZetaWindowGain` from the literature package inside the HVR branch.

## Why the current closure is still larger than necessary

`ZeroFreeAllOfTopG.lean` is a convenience module. It imports:

```lean
CharacterBoxes.Supply
CharacterBoxes.DivinNOfHypV
PrimitiveCosets.LevelGmLeOnFamilyScales
PrimitiveCosets.Imports
```

The specialized theorem `zeta_ne_zero_right_of_windowGain` uses only:

1. `Formalism.HC.zeroFreeOn_of_tiedWin_cyc`, defined in `TopWin.lean`;
2. `UpperTheory.Comparison₂.level_gm_le_on_family_scales`;
3. `UpperTheory.Comparison₂.formB`;
4. the supplied `ZetaWindowGain`;
5. the trivial-character rewrite to `riemannZeta`.

It does not use `TopG`, `Supply`, `DivinNOfHypV`, `hypV_of_cls`, or `eFamC_of_cls`.

A second-stage minimal provider should therefore replace the convenience import by direct imports approximately of the form

```lean
import Formalism.SharpRestriction.RamificationFrobenius.TotientGaloisClasses.TopWin
import Development.AutomorphicArithmetic.PrimitiveCosets.LevelGmLeOnFamilyScales
import Development.AutomorphicArithmetic.PrimitiveCosets.Imports
```

plus the smallest module needed for the trivial-character `LFunction_modOne_eq` rewrite if it is not already transitive.

This refactor is expected to remove the unused `Supply` and `DivinNOfHypV` branches. It is a static recommendation until its reduced closure is externally measured and compiled.

## Cache and build granularity

The published repository's cache command restores Mathlib and the whole published project cache. The repository documents the original project cache as 4.94 GB. That number reflects cache packaging granularity, not the logical dependency closure of this theorem.

Thus there are three distinct sizes:

1. **Front-level theorem socket:** a few lines.
2. **Project theorem closure:** currently 755 modules / 6.08 MB of source, likely reducible by direct imports.
3. **Distributed whole-project cache:** approximately 4.94 GB, if using the repository's all-project cache command unchanged.

For final integration, the best architecture is to retain a pinned provider environment containing the published closure and export only the theorem contract to the RH-Spine seal. The HVR research branch itself should depend only on the `RightZeroFree` proposition.

## Evidence status

The static source closure above is measured and exact for the stated cut and revision. A fresh source-matched compile, exact-type audit, and transitive axiom audit of the reduced provider remain required before A-tier promotion.
