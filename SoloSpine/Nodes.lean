import SoloboloAdmission.FiniteProgramEndpoint

/-!
# SOLOBOLO residual spine nodes — B-tier canonical form

This is a separate research spine. It does not modify the sealed RH-Spine.

The bare existence of finite syntax is intentionally NOT a spine node.
The spine begins at the first semantic actual-theta residual statement.
-/

set_option autoImplicit false
noncomputable section

namespace SoloSpine

open Filter
open scoped Topology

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

/-- A0: some finite SOLOBOLO program has compact-uniform actual residual
successor data. This is the open producer frontier. -/
def SOLOBOLOResidualSuccessor : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram, CompactResidualSuccessor G

/-- Explicit compact residual envelope forced by the residual recurrence. -/
def CompactResidualEnvelope
    (G : SoloboloAdmission.FiniteProgram) : Prop :=
  ∀ K : Set ℂ, IsCompact K → K ⊆ Complex.slitPlane →
    ∀ n : ℕ, ∀ z : ℂ, z ∈ K →
      ‖G.actualResidual n z‖ ≤
        (((n + 1 : ℕ) : ℝ) * (1 / 2 : ℝ) ^ n)

/-- A1: some finite program satisfies the explicit (n+1) 2^{-n} compact
residual envelope. -/
def SOLOBOLOResidualEnvelope : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram, CompactResidualEnvelope G

/-- A2: some finite program has actual residuals tending locally uniformly
to zero on the full slit plane. -/
def SOLOBOLOUniformResidual : Prop :=
  ∃ G : SoloboloAdmission.FiniteProgram,
    SoloboloAdmission.ActualUniformResidualCondition G

/-- A3: actual theta is nonzero everywhere off the nonpositive real cut. -/
def ThetaSlitNonvanishing : Prop :=
  ∀ z : ℂ, z ∈ Complex.slitPlane → AWPIRH.theta z ≠ 0

/-- A4: shared old-spine socket. -/
def RightHalfPlaneZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- A5: literal Mathlib root proposition. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end SoloSpine
