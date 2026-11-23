import Formalism.StatementOC

/-!
# RH Proof Spine nodes

Semantic top-level endpoints only.
No Bridge proof and no certificate checker lives on `main`.

The Admission Anchor has the same intended semantic content as the pinned
source-only `PNTCertificate.DiagonalIntegerWindows`, but the witness encoding
and the published Landau implementation remain outside the top-level Spine.
-/

set_option autoImplicit false
noncomputable section

open Complex Set

namespace RHSpine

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

/-- A₂: for every θ strictly right of 1/2, actual zeta is nonzero to the right
of θ (apart from the pole point s=1). This is semantic and does not expose the
published Landau-family implementation. -/
def AllThetaZetaZeroFree : Prop :=
  ∀ θ : ℝ, (1 : ℝ) / 2 < θ → θ < 1 →
    ∀ s : ℂ, θ < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- A₃: actual Riemann zeta is nonzero in the open right half critical strip. -/
def RightHalfPlaneZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- A₄ is deliberately the literal Mathlib root proposition. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end RHSpine
