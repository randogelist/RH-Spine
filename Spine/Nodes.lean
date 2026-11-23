import Development.AutomorphicArithmetic.PrimitiveCosets.GzEq
import Development.AutomorphicArithmetic.DedekindLFunctions.LandauTheorems.ZeroFreeOfRpowWindow
import Formalism.GammaFactorNonvanishing.RhOfRight

/-!
# RH Proof Spine nodes

This file defines only the semantic top-level endpoints.
It contains no Bridge proof and no certificate checker.

\`AdmissionAnchor\` has the same semantic content as the pinned source-only
\`PNTCertificate.DiagonalIntegerWindows\` definition.
-/

set_option autoImplicit false
noncomputable section

open Complex Set DirichletCharacter
open Formalism.HC

namespace RHSpine

/-- Singleton character family for the actual Riemann zeta function. -/
def zetaFamily : Deduction.CharFamily where
  ι := Unit
  fin := inferInstance
  N := fun _ => 1
  nz := fun _ => inferInstance
  χ := fun _ => (1 : DirichletCharacter ℂ 1)
  a := fun _ => 1
  a_pos := fun _ => one_pos
  adm := fun _ => Or.inl rfl

/-- Natural stage index used by the Admission Anchor. -/
def stageQ (shift stage : ℕ) : ℕ :=
  shift + stage + 1

/-- Natural-power encoding of the multiplicative interval with exponent 4/3. -/
def IntegerWindow (M : ℕ) (y : ℝ) : Prop :=
  (M : ℝ) ≤ y ∧ y ^ 3 ≤ (M : ℝ) ^ 4

/-- A₀: certificate-neutral semantic entry point to the Proof Spine. -/
def AdmissionAnchor : Prop :=
  ∃ shift : ℕ, ∃ start : ℕ → ℕ,
    ∀ stage : ℕ,
      max (stage + 1) 5 ≤ start stage ∧
      ∀ y : ℝ,
        IntegerWindow (start stage) y →
        Formalism.Gz y ^ (2 * stageQ shift stage + 1) ≤
          y ^ (stageQ shift stage + 1)

/-- A₁: arbitrarily late critical Riesz windows for every exponent > 1/2. -/
def CofinalCriticalRieszWindows : Prop :=
  ∀ θ : ℝ, (1 : ℝ) / 2 < θ → θ < 1 →
    ∀ Y₀ : ℝ, ∃ Y : ℝ,
      Y₀ ≤ Y ∧
      ∀ y : ℝ,
        y ∈ Set.Icc Y (Y ^ ((4 : ℝ) / 3)) →
        Formalism.Gz y ≤ y ^ θ

/-- A₂: every critical exponent above 1/2 gives zeta-family zero-freeness. -/
def AllThetaZetaZeroFree : Prop :=
  ∀ θ : ℝ, (1 : ℝ) / 2 < θ → θ < 1 →
    Deduction.ZeroFree zetaFamily θ

/-- A₃: actual Riemann zeta is nonzero in the open right half critical strip. -/
def RightHalfPlaneZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- A₄ is deliberately the literal Mathlib root proposition. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end RHSpine
