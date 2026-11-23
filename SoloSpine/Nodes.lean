import SoloboloAdmission.FiniteProgramEndpoint

/-!
# SOLOBOLO residual spine nodes

This is a separate research spine. It does not modify RHSpine.AdmissionAnchor
or any sealed RH-Spine bridge.

The finite-program datum is deliberately separated from the first substantive
analytic node. S0 is trivially inhabited finite syntax; B0 is therefore the
visible mathematical task of constructing some finite program whose actual
theta residual admits the required compact-uniform successor budget.
-/

set_option autoImplicit false
noncomputable section

namespace SoloSpine

open Filter
open scoped Topology

/-- S0: finite SOLOBOLO syntax exists. This contains no actual-theta claim. -/
def FiniteGeneratorAvailable : Prop :=
  Nonempty SoloboloAdmission.FiniteProgram

/-- A concrete inert syntax inhabitant, used only to show S0 is nonempty. -/
def zeroGenerator : SoloboloAdmission.FiniteProgram where
  additionalRank := 0
  nodeExpr := .literal 0
  massExpr := .literal 0

theorem finiteGeneratorAvailable : FiniteGeneratorAvailable :=
  ⟨zeroGenerator⟩

/-- Compact-wise actual residual majorants satisfying the exact SOLOBOLO
successor recurrence. -/
def CompactResidualSuccessor
    (G : SoloboloAdmission.FiniteProgram) : Prop :=
  ∀ K : Set ℂ, IsCompact K → K ⊆ Complex.slitPlane →
    ∃ e : ℕ → ℝ,
      (∀ n : ℕ, 0 ≤ e n) ∧
      (∀ n : ℕ, ∀ z : ℂ, z ∈ K →
        ‖G.actualResidual n z‖ ≤ e n) ∧
      SoloboloAdmission.ResidualBudget e

/-- S1: some finite program has compact-uniform actual residual successor data. -/
def ResidualSuccessorExists : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram, CompactResidualSuccessor G

/-- Explicit compact residual envelope forced by ResidualBudget.upper. -/
def CompactResidualEnvelope
    (G : SoloboloAdmission.FiniteProgram) : Prop :=
  ∀ K : Set ℂ, IsCompact K → K ⊆ Complex.slitPlane →
    ∀ n : ℕ, ∀ z : ℂ, z ∈ K →
      ‖G.actualResidual n z‖ ≤
        (((n + 1 : ℕ) : ℝ) * (1 / 2 : ℝ) ^ n)

/-- S2: some finite program satisfies the explicit (n+1)2^{-n} envelope. -/
def ResidualEnvelopeExists : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram, CompactResidualEnvelope G

/-- S3: some finite program has actual residuals tending locally uniformly
to zero on the full slit plane. -/
def UniformResidualExists : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram,
    SoloboloAdmission.ActualUniformResidualCondition G

/-- S4: actual theta is nonzero everywhere off the nonpositive real cut. -/
def ThetaSlitNonvanishing : Prop :=
  ∀ z : ℂ, z ∈ Complex.slitPlane → AWPIRH.theta z ≠ 0

/-- S5: shared old-spine socket. -/
def RightHalfPlaneZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- S6: literal Mathlib root proposition. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end SoloSpine
