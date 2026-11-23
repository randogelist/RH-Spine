import PNTCertificate.Canonical

/-!
# Odd-power critical arithmetic

SOURCE_ONLY candidate. No local Lean, Lake, kernel, or checker execution was
used while preparing this file.

For `q : Nat`, the exponent

  (q + 1) / (2*q + 1) = 1/2 + 1/(4*q + 2)

approaches the critical exponent from above. The denominator is odd, so order
can be cleared by a natural power without inserting an absolute value or a
positive-part operation.
-/

set_option autoImplicit false
noncomputable section

namespace PNTCertificate

/-- Stage index used by the diagonal stream. -/
def stageQ (shift stage : ℕ) : ℕ := shift + stage + 1

/-- Cofinal critical exponents with odd denominator. -/
def oddExponent (q : ℕ) : ℝ :=
  ((q + 1 : ℕ) : ℝ) / ((2 * q + 1 : ℕ) : ℝ)

/-- The denominator `2*q+1` is odd. -/
theorem oddIndex (q : ℕ) : Odd (2 * q + 1) := by
  exact ⟨q, by omega⟩

/-- Explicit distance from the critical exponent. -/
theorem oddExponent_eq_half_add (q : ℕ) :
    oddExponent q = (1 : ℝ) / 2 + 1 / (2 * ((2 * q + 1 : ℕ) : ℝ)) := by
  have hden : (((2 * q + 1 : ℕ) : ℝ)) ≠ 0 := by positivity
  unfold oddExponent
  push_cast
  field_simp [hden]
  ring

theorem oddExponent_pos (q : ℕ) : 0 < oddExponent q := by
  unfold oddExponent
  positivity

theorem oddExponent_lt_one {q : ℕ} (hq : 1 ≤ q) :
    oddExponent q < 1 := by
  unfold oddExponent
  rw [div_lt_one (by positivity : 0 < (((2 * q + 1 : ℕ) : ℝ)))]
  push_cast
  exact_mod_cast (by omega : q + 1 < 2 * q + 1)

/-- Raising the matching real power to its odd denominator clears the
rational exponent. -/
theorem rpow_pow_oddExponent
    {x : ℝ} (hx : 0 ≤ x) (q : ℕ) :
    (x ^ oddExponent q) ^ (2 * q + 1) = x ^ (q + 1) := by
  rw [← Real.rpow_natCast]
  rw [← Real.rpow_mul hx]
  have hden : (((2 * q + 1 : ℕ) : ℝ)) ≠ 0 := by positivity
  have hexponent :
      oddExponent q * (((2 * q + 1 : ℕ) : ℝ)) = ((q + 1 : ℕ) : ℝ) := by
    unfold oddExponent
    field_simp [hden]
  rw [hexponent, Real.rpow_natCast]

/-- Exact sign-preserving arithmetic translation. -/
theorem oddPower_le_iff_le_rpow
    {g x : ℝ} (hx : 0 ≤ x) (q : ℕ) :
    g ^ (2 * q + 1) ≤ x ^ (q + 1) ↔
      g ≤ x ^ oddExponent q := by
  rw [← rpow_pow_oddExponent hx q]
  exact (oddIndex q).pow_le_pow

/-- For every exponent strictly to the right of `1/2` and every requested
height, a sufficiently late diagonal stage lies below that exponent and above
that height. -/
theorem exists_diagonal_stage
    (shift : ℕ) {θ : ℝ} (hθ : (1 : ℝ) / 2 < θ) (Y₀ : ℝ) :
    ∃ stage : ℕ,
      Y₀ ≤ (((stage + 1 : ℕ) : ℝ)) ∧
      oddExponent (stageQ shift stage) < θ := by
  let δ : ℝ := θ - (1 : ℝ) / 2
  have hδ : 0 < δ := by
    dsimp [δ]
    linarith
  obtain ⟨stage, hstage⟩ := exists_nat_gt (max Y₀ (1 / δ))
  have hheight : Y₀ < (stage : ℝ) :=
    lt_of_le_of_lt (le_max_left _ _) hstage
  have hrecip : 1 / δ < (stage : ℝ) :=
    lt_of_le_of_lt (le_max_right _ _) hstage
  have hnat : stage < stageQ shift stage := by
    unfold stageQ
    omega
  have hdiag : (stage : ℝ) < (stageQ shift stage : ℝ) := by
    exact_mod_cast hnat
  have hrecip' : 1 / δ < (stageQ shift stage : ℝ) :=
    hrecip.trans hdiag
  have hprod : 1 < (stageQ shift stage : ℝ) * δ := by
    exact (div_lt_iff₀ hδ).mp hrecip'
  have hprod' :
      1 < (2 * (((2 * stageQ shift stage + 1 : ℕ) : ℝ))) * δ := by
    push_cast
    have hq0 : 0 ≤ (stageQ shift stage : ℝ) := by positivity
    nlinarith
  have hsmall :
      1 / (2 * (((2 * stageQ shift stage + 1 : ℕ) : ℝ))) < δ := by
    apply (div_lt_iff₀
      (by positivity : 0 < 2 * (((2 * stageQ shift stage + 1 : ℕ) : ℝ)))).2
    simpa [mul_comm] using hprod'
  refine ⟨stage, ?_, ?_⟩
  · have : (stage : ℝ) ≤ (((stage + 1 : ℕ) : ℝ)) := by
      exact_mod_cast Nat.le_succ stage
    exact (le_of_lt hheight).trans this
  · rw [oddExponent_eq_half_add]
    dsimp [δ] at hsmall
    linarith

end PNTCertificate
