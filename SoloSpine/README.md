# SOLOBOLO residual spine

Branch: `research/solobolo-residual-spine`

This branch is intentionally self-contained with respect to project-specific
SOLOBOLO source: the exact `AWPIRH`, `AngularMaster`, and
`SoloboloAdmission` modules used by the chain are vendored at their native
module paths from `Riemann-Hypothesis-Final@8e8828f...`.

The old sealed `Spine/` is untouched.

## New spine

```text
S0  FiniteGeneratorAvailable
 -> S1 ResidualSuccessorExists
 -> S2 ResidualEnvelopeExists
 -> S3 UniformResidualExists
 -> S4 ThetaSlitNonvanishing
 -> S5 RightHalfPlaneZeroFree
 -> S6 _root_.RiemannHypothesis
```

The conceptual "finite generator -> actual residual successor" step is B0.
S0 is deliberately trivial finite syntax, so B0 cannot hide the real analytic
construction.

## Initial bridge status

- B0: OPEN — construct a finite program with the compact-uniform actual
  residual successor recurrence.
- B1: PREPARED FROM `ResidualBudget.upper`; needs source integration and
  external verification.
- B2: OPEN — explicit `(n+1)2^{-n}` compact envelope -> locally uniform
  residual convergence.
- B3: SOURCE IDENTITY available via
  `FiniteProgram.theta_nonvanishing_of_uniformResidual`; recovered source
  still needs matching external verification.
- B4: NEW small theta/zeta geometry adapter; not yet written as a proof.
- B5: existing frozen RH-Spine endpoint, exact mathematical producer
  `Formalism.VW.rh_of_right`.

No local Lean/Lake/kernel execution has been performed.
