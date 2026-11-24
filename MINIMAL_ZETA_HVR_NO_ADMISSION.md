# Minimal premise-free zeta → HVR → RH seal

This route contains no admission checker, finite witness search, or certificate branch.

## Public theorem graph

```text
PNTCertificate.ZetaOnly.publishedRightZeroFree : RightZeroFree
RHSpine.MinimalZetaHVR.H00_of_rightZeroFree    : RightZeroFree → H00
RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one : H00 → RiemannHypothesis
```

The final seal is only

```lean
theorem RHSpine.MinimalZetaHVR.publishedRH_via_minimalHVR :
    _root_.RiemannHypothesis :=
  RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one
    (RHSpine.MinimalZetaHVR.H00_of_rightZeroFree
      PNTCertificate.ZetaOnly.publishedRightZeroFree)
```

## Source layout

```text
PNTCertificate/ZetaOnlyCore.lean
PNTCertificate/ZetaOnlyInputs.lean
PNTCertificate/ZetaOnlyPublished.lean
Spine/MinimalZetaHVR/RightZeroFreeToH00.lean
Spine/MinimalZetaHVR/Seal.lean
```

The matching build order is recorded in:

```text
minimal-zeta-hvr-seal-modules.txt
```

## Sole new bridge

The only new mathematical theorem is

```lean
theorem H00_of_rightZeroFree
    (hZF : RightZeroFree) :
    RH_HilbertLimit.TwoRoutes.H00
```

Its proof remains inside one module:

```text
RightZeroFree
  → every actual theta zero is real nonpositive
  → every canonical node is real nonnegative
  → canonical mass one gives every node ≤ 1
  → every actual Bernstein weight is nonnegative
  → H00_of_actual_weights_nonnegative
  → H00
```

No intermediate proposition is required by the public interface.

## Minimal imports on the HVR side

The bridge imports only:

```text
RH_HilbertLimit.CanonicalPowerSums
RH_HilbertLimit.Spectral
RH_HilbertLimit.TwoRoutes.RouteOne
```

The following are deliberately outside this build plan:

```text
HausdorffMeasure
MeasureResolvent
ActualHerglotzClosure
ActualGPRegular
DiagonalIntegerWindows
AdmissionAnchor
all certificate/checker/search modules
```

The measure/resolvent and anti-Herglotz route remains an independent analytic
cross-check, not part of the smallest final seal.

## Provider side

The published provider specializes to zeta before zero-freeness:

```lean
publishedRightZeroFree :=
  rightZeroFree_of_windowGain publishedWindowGain
```

It does not pass through `EveryCharacter`, the published RH theorem, or the
diagonal-PNT extraction layer.

## Pin obstruction

The published provider is pinned to Lean 4.33.1 / Mathlib
`0df444a360eaa60ab8c11dca51a86af692955474`.
The current HVR source is pinned to Lean 4.33.0 / Mathlib
`db584cd6d46c92f209a44c0f1c829460d327499d`.

Therefore the prepared source is not A-tier until the three imported HVR
modules and the bridge are compiled in the published provider environment,
followed by exact-type and transitive axiom audits.

## Exact frontier

The provider and bridge sources are now explicit.  The remaining evidence task is:

```text
compile the five-module seal at one common pin
+ audit publishedRightZeroFree
+ audit H00_of_rightZeroFree
+ audit publishedRH_via_minimalHVR
```

No additional mathematical premise is permitted in the bridge signature.
