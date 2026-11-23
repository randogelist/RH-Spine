# Front-Level Endpoint Index

Branch: `local-spine/pnt-rightzf-actualgp-rh`

## Operating idea

A spine may be designed against an exact Lean theorem contract while its proof graph remains in a separately pinned backstream. The contract does not erase premises: every premise displayed in `frontlevel_lean` remains an explicit source node or bridge input.

Only `FROZEN_A_TIER_EXACT` entries are immediately ready for final composition. `EXTERNAL_COMPILED_AXIOM_AUDITED` entries need a dedicated exact-type cutout at integration; `SOURCE_PRESENT_AUDIT_PENDING` entries are conditional design contracts only.

## Evidence classes

| Class | Meaning |
|---|---|
| `FROZEN_A_TIER_EXACT` | Matching external compilation, exact type audit, transitive axiom audit, and no unresolved hidden mathematical premise. Ready for final composition at the pinned provider revision. |
| `EXTERNAL_COMPILED_AXIOM_AUDITED` | Provider revision compiled and declaration appears in the transitive axiom audit, but this registry has no dedicated exact front-level type receipt for that declaration. Usable for spine design; final merge must add an exact-type cutout. |
| `SOURCE_PRESENT_AUDIT_PENDING` | Provider source and exact declaration are present, but matching external compile/exact-type/transitive-axiom evidence is pending. Usable as a conditional contract only. |
| `OPEN_SOCKET_NO_PROVIDER` | Exact desired signature exists only as a design socket; no provider theorem is indexed. |
| `DEFERRED_LANGUAGE_EXTENSION` | The reduced target requires a checker or certificate-language extension before a sound provider can exist. |

## Indexed providers

### RHSPINE-A0-RH

```lean
RHSpine.rh_of_admission_anchor : RHSpine.AdmissionAnchor → _root_.RiemannHypothesis
```

- Family: `RH_SPINE`
- Shape/orientation: `implication` / `forward`
- Evidence: `FROZEN_A_TIER_EXACT`
- Provider: `randogelist/RH-Spine@f33e33af1087297b7b2c797f2ddb92a8a2df608b::Spine/TopLevel.lean::RHSpine.rh_of_admission_anchor`
- Backstream: Preserved sealed AdmissionAnchor suffix.
- Final-merge ready now: `YES`

### RHSPINE-S0-S1

```lean
RHSpine.Structural.s0_to_s1 : RHSpine.Structural.S0 → RHSpine.Structural.S1
```

- Family: `RH_SPINE`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::Spine/StructuralBridges.lean::RHSpine.Structural.s0_to_s1`
- Backstream: Published literature package plus VWin to the zeta-window cut.
- Final-merge ready now: `NO`

### RHSPINE-S1-S2

```lean
RHSpine.Structural.s1_to_s2 : RHSpine.Structural.S1 → RHSpine.Structural.S2
```

- Family: `RH_SPINE`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::Spine/StructuralBridges.lean::RHSpine.Structural.s1_to_s2`
- Backstream: Diagonal extraction from the zeta-window gain.
- Final-merge ready now: `NO`

### RHSPINE-S2-A0

```lean
RHSpine.Structural.s2_to_admissionAnchor : RHSpine.Structural.S2 → RHSpine.AdmissionAnchor
```

- Family: `RH_SPINE`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::Spine/StructuralBridges.lean::RHSpine.Structural.s2_to_admissionAnchor`
- Backstream: Definitional transport of the diagonal integer-window stream into the preserved socket.
- Final-merge ready now: `NO`

### RHSPINE-PUBLISHED-S0

```lean
RHSpine.Structural.published_s0 : RHSpine.Structural.S0
```

- Family: `RH_SPINE`
- Shape/orientation: `closed` / `direct`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::Spine/StructuralBridges.lean::RHSpine.Structural.published_s0`
- Backstream: Published row and local-Langlands constructors.
- Final-merge ready now: `NO`

### RHSPINE-PUBLISHED-A0

```lean
RHSpine.Structural.published_admissionAnchor : RHSpine.AdmissionAnchor
```

- Family: `RH_SPINE`
- Shape/orientation: `closed` / `direct`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::Spine/StructuralBridges.lean::RHSpine.Structural.published_admissionAnchor`
- Backstream: Composition of published_s0 with the prepared structural prefix.
- Final-merge ready now: `NO`

### PNT-WINDOW-RIGHTZF

```lean
PNTCertificate.zeta_ne_zero_right_of_windowGain : PNTCertificate.ZetaWindowGain → ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0
```

- Family: `PNT`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedCut.lean::PNTCertificate.zeta_ne_zero_right_of_windowGain`
- Backstream: Character-box Chebyshev window and zero-free adapters.
- Final-merge ready now: `NO`

### PNT-WINDOW-RH

```lean
PNTCertificate.nativeRH_of_zetaWindowGain : PNTCertificate.ZetaWindowGain → _root_.RiemannHypothesis
```

- Family: `PNT`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedCut.lean::PNTCertificate.nativeRH_of_zetaWindowGain`
- Backstream: Right-half-plane zero-freeness followed by the published rh_of_right adapter.
- Final-merge ready now: `NO`

### PNT-LITERATURE-VWIN-WINDOW

```lean
PNTCertificate.zetaWindowGain_of_literature_of_vWin : UpperTheory.LiteratureTheorems.OpenLiteratureStatements → UpperTheory.Top.VWin → PNTCertificate.ZetaWindowGain
```

- Family: `PNT`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedLiterature.lean::PNTCertificate.zetaWindowGain_of_literature_of_vWin`
- Backstream: Published theta, matching, covolume, local-Langlands and VWin source graph.
- Final-merge ready now: `NO`

### PNT-PUBLISHED-WINDOW

```lean
PNTCertificate.publishedZetaWindowGain : PNTCertificate.ZetaWindowGain
```

- Family: `PNT`
- Shape/orientation: `closed` / `direct`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedLiterature.lean::PNTCertificate.publishedZetaWindowGain`
- Backstream: Published row plus RecTExists plus VWin construction.
- Final-merge ready now: `NO`

### PNT-PUBLISHED-DIAGONAL

```lean
PNTCertificate.publishedDiagonalIntegerWindows : PNTCertificate.DiagonalIntegerWindows
```

- Family: `PNT`
- Shape/orientation: `closed` / `direct`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedLiterature.lean::PNTCertificate.publishedDiagonalIntegerWindows`
- Backstream: Published zeta-window gain followed by diagonal integer-window extraction.
- Final-merge ready now: `NO`

### PNT-PUBLISHED-RH

```lean
PNTCertificate.publishedRH_via_diagonalPNT : _root_.RiemannHypothesis
```

- Family: `PNT`
- Shape/orientation: `closed` / `direct`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/RH-Spine@main::PNTCertificate/PublishedLiterature.lean::PNTCertificate.publishedRH_via_diagonalPNT`
- Backstream: Published source graph to zeta windows to diagonal PNT to literal RH.
- Final-merge ready now: `NO`

### HVR-H00-RH

```lean
RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one : RH_HilbertLimit.TwoRoutes.H00 → _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `implication` / `forward`
- Evidence: `FROZEN_A_TIER_EXACT`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/TwoRoutes/RouteOne.lean::RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one`
- Backstream: Zero cancellation to constant variation to subexponential actual spectral closure.
- Final-merge ready now: `YES`

### HVR-H00-IFF-RH

```lean
RH_HilbertLimit.TwoRoutes.H00_iff_nativeRH_route_one : RH_HilbertLimit.TwoRoutes.H00 ↔ _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `FROZEN_A_TIER_EXACT`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/TwoRoutes/RouteOne.lean::RH_HilbertLimit.TwoRoutes.H00_iff_nativeRH_route_one`
- Backstream: Route-one H00 closure plus the retained RH-to-zero-budget converse.
- Final-merge ready now: `YES`

### HVR-H00-CANCELLATION

```lean
RH_HilbertLimit.TwoRoutes.H00_iff_all_cancellation_zero : RH_HilbertLimit.TwoRoutes.H00 ↔ ∀ n : ℕ, RH_HilbertLimit.rowCancellation RH_HilbertLimit.actualNormalizedMoment n = 0
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/TwoRoutes/RouteOne.lean::RH_HilbertLimit.TwoRoutes.H00_iff_all_cancellation_zero`
- Backstream: Definitional H00 expansion through zeroBudgetCandidate admissibility.
- Final-merge ready now: `NO`

### HVR-H00-VARIATION

```lean
RH_HilbertLimit.TwoRoutes.H00_iff_all_variation_one : RH_HilbertLimit.TwoRoutes.H00 ↔ ∀ n : ℕ, RH_HilbertLimit.actualVariation n = 1
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/TwoRoutes/RouteOne.lean::RH_HilbertLimit.TwoRoutes.H00_iff_all_variation_one`
- Backstream: Exact cancellation identity plus degree-zero normalization.
- Final-merge ready now: `NO`

### HVR-H00-WEIGHTS

```lean
RH_HilbertLimit.TwoRoutes.H00_iff_actual_weights_nonnegative : RH_HilbertLimit.TwoRoutes.H00 ↔ ∀ N j : ℕ, j ≤ N → 0 ≤ RH_HilbertLimit.actualWeight N j
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/TwoRoutes/RouteOne.lean::RH_HilbertLimit.TwoRoutes.H00_iff_actual_weights_nonnegative`
- Backstream: Variation-one iff Bernstein row nonnegativity.
- Final-merge ready now: `NO`

### HVR-SUBEXP-IFF-RH

```lean
RH_HilbertLimit.canonical_actual_subexponential_iff_nativeRH : RH_HilbertLimit.Subexponential RH_HilbertLimit.actualVariation ↔ _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/AnalyticClosure.lean::RH_HilbertLimit.canonical_actual_subexponential_iff_nativeRH`
- Backstream: Constructed canonical actual calibration and dominant extraction.
- Final-merge ready now: `NO`

### HVR-BUDGET-IFF-RH

```lean
RH_HilbertLimit.exists_admissible_cancellationBudget_iff_nativeRH : (∃ W : RH_HilbertLimit.CancellationBudget, W.Admissible) ↔ _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/ActualCancellationWitness.lean::RH_HilbertLimit.exists_admissible_cancellationBudget_iff_nativeRH`
- Backstream: Cancellation identity to eventual natural growth to subexponential closure.
- Final-merge ready now: `NO`

### HVR-EVENTUAL-CANCELLATION-RH

```lean
RH_HilbertLimit.nativeRH_of_exists_eventual_cancellation_bound : (∃ N K : ℕ, ∀ n : ℕ, N ≤ n → RH_HilbertLimit.rowCancellation RH_HilbertLimit.actualNormalizedMoment n ≤ (K : ℝ) * RH_HilbertLimit.actualVariation n) → _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `implication` / `forward`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/ActualCancellationWitness.lean::RH_HilbertLimit.nativeRH_of_exists_eventual_cancellation_bound`
- Backstream: Expanded cancellation-budget endpoint.
- Final-merge ready now: `NO`

### HVR-ROOTONE-IFF-RH

```lean
RH_HilbertLimit.canonical_actual_root_one_iff_nativeRH : Tendsto (RH_HilbertLimit.rootScale RH_HilbertLimit.actualVariation) atTop (𝓝 1) ↔ _root_.RiemannHypothesis
```

- Family: `HVR`
- Shape/orientation: `iff` / `forward, reverse`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/AnalyticClosure.lean::RH_HilbertLimit.canonical_actual_root_one_iff_nativeRH`
- Backstream: Actual canonical spectral radius and dominant extraction.
- Final-merge ready now: `NO`

### HVR-CANCELLATION-IDENTITY

```lean
RH_HilbertLimit.rowCancellation_eq : ∀ (u : ℕ → ℝ) (n : ℕ), RH_HilbertLimit.rowCancellation u n = ((n : ℝ) + 1) * (RH_HilbertLimit.rowVariation u (n + 1) - RH_HilbertLimit.rowVariation u n)
```

- Family: `HVR`
- Shape/orientation: `universal_identity` / `rewrite_both`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/Cancellation.lean::RH_HilbertLimit.rowCancellation_eq`
- Backstream: Finite Bernstein coarsening and exact triangle-defect summation.
- Final-merge ready now: `NO`

### HVR-CANONICAL-POWER-SUMS

```lean
RH_HilbertLimit.canonicalPowerSums : RH_HilbertLimit.CanonicalPowerSums
```

- Family: `HVR`
- Shape/orientation: `closed` / `direct`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/CanonicalPowerSums.lean::RH_HilbertLimit.canonicalPowerSums`
- Backstream: Actual theta canonical product and all-order normalized power sums.
- Final-merge ready now: `NO`

### HVR-ACTUAL-CALIBRATION

```lean
RH_HilbertLimit.actualCanonicalCalibration : RH_HilbertLimit.ActualSpectralCalibration AngularMaster.ActualPairIndex
```

- Family: `HVR`
- Shape/orientation: `closed` / `direct`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/AnalyticClosure.lean::RH_HilbertLimit.actualCanonicalCalibration`
- Backstream: canonicalCalibration applied to canonicalPowerSums.
- Final-merge ready now: `NO`

### HVR-ROOT-LIMIT

```lean
RH_HilbertLimit.canonical_actual_root_tendsto_constructed : Tendsto (RH_HilbertLimit.rootScale RH_HilbertLimit.actualVariation) atTop (𝓝 (RH_HilbertLimit.spectralRadius RH_HilbertLimit.canonicalNode))
```

- Family: `HVR`
- Shape/orientation: `closed` / `direct`
- Evidence: `EXTERNAL_COMPILED_AXIOM_AUDITED`
- Provider: `randogelist/Hilber-Vector-Resolvent-Theory@c6b95fd9e3d792270026da083bddddbc72bacb22::RH_HilbertLimit/AnalyticClosure.lean::RH_HilbertLimit.canonical_actual_root_tendsto_constructed`
- Backstream: Actual canonical calibration plus dominant extraction.
- Final-merge ready now: `NO`

### GP-NOTRH-INTERIOR-POLE

```lean
NativeSolobolo.Derivations.Geometry.NOT_RH_IMPLIES_INTERIOR_CAYLEY_POLE : ∀ T : NativeSolobolo.CenteredThetaData, (¬ NativeSolobolo.RiemannHypothesis T.geometry) → ∃ a r : ℝ, NativeSolobolo.PositiveAnchor a ∧ NativeSolobolo.InteriorRadius r ∧ (NativeSolobolo.actualThetaCayleyObservable T).eval a r = none
```

- Family: `GP`
- Shape/orientation: `implication` / `forward, contrapositive`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/Riemann-Hypothesis-Final@main::Derivations/Geometry/InteriorPole.lean::NativeSolobolo.Derivations.Geometry.NOT_RH_IMPLIES_INTERIOR_CAYLEY_POLE`
- Backstream: Actual centered-theta zero geometry to the literal Cayley pole.
- Final-merge ready now: `NO`

### GP-SUBEXP-POLEGROWTH-CENTERED-RH

```lean
KQGPBKQRHilbert.AllDepth.subexponential_excludes_offline_zero : ∀ (X : NativeSolobolo.CenteredXiGeometry) (W : ℝ → ℕ → ℝ), KQGPBKQRHilbert.AllDepth.Subexponential W → KQGPBKQRHilbert.AllDepth.CanonicalPoleGrowth X W → NativeSolobolo.RiemannHypothesis X
```

- Family: `GP`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/Riemann-Hypothesis-Final@main::AllDepth/SubexpEnvelope.lean::KQGPBKQRHilbert.AllDepth.subexponential_excludes_offline_zero`
- Backstream: Canonical off-line pole growth contradicts every-base subexponential control.
- Final-merge ready now: `NO`

### GP-ACTUAL-SUBEXP-POLEGROWTH-RH

```lean
KQGPBKQRHilbert.AllDepth.actual_subexponential_and_pole_growth_imply_RH : ∀ X : NativeSolobolo.CenteredXiGeometry, KQGPBKQRHilbert.AllDepth.ActualXiZeroCoverage X → KQGPBKQRHilbert.AllDepth.CanonicalPoleGrowth X NativeSoloboloNegativity.xiWidderMoment → KQGPBKQRHilbert.AllDepth.ActualXiSubexponential → _root_.RiemannHypothesis
```

- Family: `GP`
- Shape/orientation: `implication` / `forward`
- Evidence: `SOURCE_PRESENT_AUDIT_PENDING`
- Provider: `randogelist/Riemann-Hypothesis-Final@main::AllDepth/SubexpEnvelope.lean::KQGPBKQRHilbert.AllDepth.actual_subexponential_and_pole_growth_imply_RH`
- Backstream: Centered closure plus explicit actual-zero coverage.
- Final-merge ready now: `NO`

## Open sockets—not unconditional providers

### ACTUALGP-RIGHTZF-REGULAR

```lean
RHSpine.Local.ActualGP.B2 : RHSpine.Local.ActualGP.RightZeroFree → RHSpine.Local.ActualGP.ActualMathlibGPRegular
```

- Status: `OPEN_SOCKET_NO_PROVIDER`
- First obstruction: Prove nonvanishing of both literal Mathlib-xi slit-theta denominators on every positive-anchor strict-interior Cayley pair from right-half-plane zeta zero-freeness.

### ACTUALGP-REGULAR-RH

```lean
RHSpine.Local.ActualGP.B3 : RHSpine.Local.ActualGP.ActualMathlibGPRegular → _root_.RiemannHypothesis
```

- Status: `OPEN_SOCKET_NO_PROVIDER`
- First obstruction: Bind all actual nontrivial xi zeros into the literal Cayley pole geometry and apply the interior-pole theorem contrapositively.

### DUAL-ADMISSION-PLUS-RH

```lean
nativeRH_of_dualCandidateAdmissionPlus : DualCandidateAdmissionPlus → _root_.RiemannHypothesis
```

- Status: `DEFERRED_LANGUAGE_EXTENSION`
- First obstruction: The present strict checker lacks the signed next-defect transport rule; a sound transport-aware checker and accepted payload for candidate 9747 or 10229 are required.

## Spine construction rule

1. Choose endpoint IDs and an allowed orientation.
2. Use only the exact `frontlevel_lean` contract in the local spine.
3. Keep each explicit premise visible as a node.
4. Record the provider ID rather than copying or restating its proof.
5. At final merge, pin every provider revision and run a single integration cutout containing the chosen oriented contracts and the composed root theorem.
6. Promote only after matching compilation, exact-type, transitive-axiom, premise, and integrated-composition audits.

## Non-effects

- This index does not mutate the canonical Main Spine.
- It does not inhabit `H00`, an admissible cancellation budget, the GP regularity socket, or any certificate admission proposition.
- It does not promote source-present PNT or GP declarations.
- It does not run Lean locally.
