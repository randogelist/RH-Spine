# Local Spine — PNT / RightZF / Actual GP / RH

Branch: `local-spine/pnt-rightzf-actualgp-rh`

## Exact route

```text
G0 = published structural source S0
  -> G1 = PNTCertificate.ZetaWindowGain
  -> G2 = right-half-plane zeta zero-freeness
  -> G3 = literal Mathlib-xi GP regularity
  -> G4 = _root_.RiemannHypothesis
```

The GP node uses the actual entire Mathlib xi normalization

```text
(1 + s * (s - 1) * completedRiemannZeta₀ s) / 2
```

then centers at `1/2`, passes through the principal square root, and evaluates
the logarithmic-derivative GP observable on the conjugate Cayley pair.

## Bridge accounting

- `B0 : G0 -> G1` — prepared from the existing structural source bridge.
- `B1 : G1 -> G2` — prepared from `zeta_ne_zero_right_of_windowGain`.
- `B2 : G2 -> G3` — open analytic Cayley-denominator bridge.
- `B3 : G3 -> G4` — open actual-zero/pole-exclusion bridge.

`conditional_published_rh` composes the published source through `B0` and `B1`
and exposes exactly `B2` and `B3` as the remaining premises.

This is a branch-local spine only. It does not reroute `main`, mutate the frozen
`AdmissionAnchor -> RH` suffix, or claim A-tier evidence. Local Lean execution
was not used.
