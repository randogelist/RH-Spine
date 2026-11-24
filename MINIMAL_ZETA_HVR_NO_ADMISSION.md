# Minimal premise-free zeta → HVR → RH seal

This route contains no admission checker, finite witness search, or certificate branch.

## Public theorem graph

```text
publishedRightZeroFreeZetaDirect : RightZeroFree
H00_of_rightZeroFree             : RightZeroFree → H00
nativeRH_of_H00_route_one        : H00 → RiemannHypothesis
```

The final seal is only

```lean
theorem publishedRH_via_minimalHVR : _root_.RiemannHypothesis :=
  RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one
    (H00_of_rightZeroFree
      RHSpine.PublishedProvider.publishedRightZeroFreeZetaDirect)
```

## Sole new bridge

The only new mathematical theorem should be

```lean
theorem H00_of_rightZeroFree
    (hZF : RightZeroFree) :
    RH_HilbertLimit.TwoRoutes.H00
```

Its internal proof may use the canonical actual nodes, but no intermediate node
needs to be exposed in the final interface:

```text
RightZeroFree
  → every actual theta zero is real nonpositive
  → every canonical node is real nonnegative
  → canonical mass one gives every node ≤ 1
  → every actual Bernstein weight is nonnegative
  → H00_of_actual_weights_nonnegative
  → H00
```

## Minimal imports on the HVR side

The seal should use the route-one suffix, not the measure/resolvent suffix:

```text
RH_HilbertLimit.TwoRoutes.RouteOne
+ the smallest actual canonical-node/weight HasSum provider
+ the neutral RightZeroFree interface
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
publishedRightZeroFreeZetaDirect :=
  zeta_ne_zero_right_of_windowGain publishedZetaWindowGain
```

It must not pass through `EveryCharacter` or the published RH theorem.

## Exact frontier

After the provider is externally verified, only this edge remains to construct
and audit:

```text
RightZeroFree → H00
```

No additional mathematical premise is permitted in that bridge signature.
