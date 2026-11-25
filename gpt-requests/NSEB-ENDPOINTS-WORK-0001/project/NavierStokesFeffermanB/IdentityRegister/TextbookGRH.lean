import Mathlib.NumberTheory.LSeries.DirichletContinuation

/-!
# Textbook Dirichlet GRH hypothesis endpoint

This module registers the textbook generalized Riemann hypothesis for actual
Dirichlet L-functions as an explicit input interface. It contains no proof of
GRH and declares no global axiom.

A consumer may use either

* an explicit hypothesis `hGRH : TextbookGeneralizedRiemannHypothesis`, or
* a structured input `input : TextbookGRHInput`.

The universal endpoint instantiates to every positive modulus and every
Dirichlet character, including imprimitive characters.
-/

namespace NavierStokesFeffermanB.IdentityRegister

/-- Textbook Dirichlet GRH specialized to one character: every zero of the
actual Dirichlet L-function in the open critical strip lies on `re s = 1 / 2`. -/
def TextbookDirichletGRHFor {N : ℕ} [NeZero N]
    (χ : DirichletCharacter ℂ N) : Prop :=
  ∀ s : ℂ,
    0 < s.re →
    s.re < 1 →
    DirichletCharacter.LFunction χ s = 0 →
    s.re = 1 / 2

/-- The textbook all-Dirichlet-character generalized Riemann hypothesis. -/
def TextbookGeneralizedRiemannHypothesis : Prop :=
  ∀ (N : ℕ) [NeZero N] (χ : DirichletCharacter ℂ N),
    TextbookDirichletGRHFor χ

/-- Compatibility name for the standard published endpoint wording. -/
abbrev DirichletLZerosOnLine : Prop :=
  TextbookGeneralizedRiemannHypothesis

/-- Structured hypothesis input for downstream NSE-B adapters. This structure
packages the assumption; constructing a value still requires supplying GRH. -/
structure TextbookGRHInput : Prop where
  hypothesis : TextbookGeneralizedRiemannHypothesis

/-- Instantiate textbook GRH at one modulus and one Dirichlet character. -/
theorem TextbookGeneralizedRiemannHypothesis.instantiate
    (hGRH : TextbookGeneralizedRiemannHypothesis)
    {N : ℕ} [NeZero N]
    (χ : DirichletCharacter ℂ N) :
    TextbookDirichletGRHFor χ :=
  hGRH N χ

/-- Instantiate the structured textbook-GRH input at one character. -/
theorem TextbookGRHInput.instantiate
    (input : TextbookGRHInput)
    {N : ℕ} [NeZero N]
    (χ : DirichletCharacter ℂ N) :
    TextbookDirichletGRHFor χ :=
  input.hypothesis N χ

/-- Direct pointwise elimination rule for a zero in the critical strip. -/
theorem TextbookGRHInput.zero_re
    (input : TextbookGRHInput)
    {N : ℕ} [NeZero N]
    (χ : DirichletCharacter ℂ N)
    (s : ℂ)
    (h0 : 0 < s.re)
    (h1 : s.re < 1)
    (hz : DirichletCharacter.LFunction χ s = 0) :
    s.re = 1 / 2 :=
  input.hypothesis N χ s h0 h1 hz

end NavierStokesFeffermanB.IdentityRegister
