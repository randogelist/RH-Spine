import Spine.Nodes

/-!
# Bridge 0: diagonal integer windows to cofinal critical Riesz windows

Exact top-level target:

  AdmissionAnchor → CofinalCriticalRieszWindows

This Bridge is purely elementary once the semantic Admission Anchor is given.
No certificate checker, Landau theorem, zero-free statement, or later Spine node
is used.
-/

set_option autoImplicit false
noncomputable section

open Complex Set

namespace RHSpine.Bridge0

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

/-- Exact sign-preserving decoding of the Admission Anchor's odd-power bound. -/
theorem oddPower_le_iff_le_rpow
    {g x : ℝ} (hx : 0 ≤ x) (q : ℕ) :
    g ^ (2 * q + 1) ≤ x ^ (q + 1) ↔
      g ≤ x ^ oddExponent q := by
  rw [← rpow_pow_oddExponent hx q]
  exact (oddIndex q).pow_le_pow

/-- For every exponent strictly to the right of 1/2 and every requested
height, a sufficiently late stage lies below that exponent and above that
height. -/
theorem exists_diagonal_stage
    (shift : ℕ) {θ : ℝ} (hθ : (1 : ℝ) / 2 < θ) (Y₀ : ℝ) :
    ∃ stage : ℕ,
      Y₀ ≤ (((stage + 1 : ℕ) : ℝ)) ∧
      oddExponent (RHSpine.stageQ shift stage) < θ := by
  let δ : ℝ := θ - (1 : ℝ) / 2
  have hδ : 0 < δ := by
    dsimp [δ]
    linarith
  obtain ⟨stage, hstage⟩ := exists_nat_gt (max Y₀ (1 / δ))
  have hheight : Y₀ < (stage : ℝ) :=
    lt_of_le_of_lt (le_max_left _ _) hstage
  have hrecip : 1 / δ < (stage : ℝ) :=
    lt_of_le_of_lt (le_max_right _ _) hstage
  have hnat : stage < RHSpine.stageQ shift stage := by
    unfold RHSpine.stageQ
    omega
  have hdiag : (stage : ℝ) < (RHSpine.stageQ shift stage : ℝ) := by
    exact_mod_cast hnat
  have hrecip' : 1 / δ < (RHSpine.stageQ shift stage : ℝ) :=
    hrecip.trans hdiag
  have hprod : 1 < (RHSpine.stageQ shift stage : ℝ) * δ := by
    exact (div_lt_iff₀ hδ).mp hrecip'
  have hprod' :
      1 < (2 * (((2 * RHSpine.stageQ shift stage + 1 : ℕ) : ℝ))) * δ := by
    push_cast
    have hq0 : 0 ≤ (RHSpine.stageQ shift stage : ℝ) := by positivity
    nlinarith
  have hsmall :
      1 / (2 * (((2 * RHSpine.stageQ shift stage + 1 : ℕ) : ℝ))) < δ := by
    exact (div_lt_iff₀
      (by positivity :
        0 < 2 * (((2 * RHSpine.stageQ shift stage + 1 : ℕ) : ℝ)))).2
      hprod'
  refine ⟨stage, ?_, ?_⟩
  · have : (stage : ℝ) ≤ (((stage + 1 : ℕ) : ℝ)) := by
      exact_mod_cast Nat.le_succ stage
    exact (le_of_lt hheight).trans this
  · rw [oddExponent_eq_half_add]
    dsimp [δ] at hsmall
    linarith

/-- A real-power `4/3` window is contained in the cubic/quartic integer
window used by the Admission Anchor. -/
theorem integerWindow_of_rpow_window
    {M : ℕ} {y : ℝ} (hM : 1 ≤ M)
    (hy : y ∈ Set.Icc (M : ℝ) ((M : ℝ) ^ ((4 : ℝ) / 3))) :
    RHSpine.IntegerWindow M y := by
  constructor
  · exact hy.1
  · have hMpos : (0 : ℝ) < M := by
      exact_mod_cast (lt_of_lt_of_le Nat.zero_lt_one hM)
    have hM0 : (0 : ℝ) ≤ M := hMpos.le
    have hy0 : 0 ≤ y :=
      hM0.trans hy.1
    have hpow :
        y ^ 3 ≤ (((M : ℝ) ^ ((4 : ℝ) / 3)) ^ 3) :=
      pow_le_pow_left₀ hy0 hy.2 3
    calc
      y ^ 3 ≤ (((M : ℝ) ^ ((4 : ℝ) / 3)) ^ 3) := hpow
      _ = (M : ℝ) ^ 4 := by
        rw [← Real.rpow_natCast]
        rw [← Real.rpow_mul hM0]
        norm_num
        rw [Real.rpow_natCast]

/-- Bridge B0 with the exact frozen top-level signature and no extra premise. -/
theorem admissionAnchor_to_cofinalCriticalRieszWindows :
    RHSpine.AdmissionAnchor →
      RHSpine.CofinalCriticalRieszWindows := by
  rintro ⟨shift, start, hwin⟩
  intro θ hθhalf _hθ1 Y₀
  obtain ⟨stage, hheight, hexponent⟩ :=
    exists_diagonal_stage shift hθhalf Y₀
  obtain ⟨hstart, hstage⟩ := hwin stage
  have hstageStart : stage + 1 ≤ start stage :=
    (le_max_left (stage + 1) 5).trans hstart
  have hone : 1 ≤ start stage := by
    have hfive : 5 ≤ start stage :=
      (le_max_right (stage + 1) 5).trans hstart
    omega
  refine ⟨(start stage : ℝ), ?_, ?_⟩
  · have hcast : (((stage + 1 : ℕ) : ℝ)) ≤ (start stage : ℝ) := by
      exact_mod_cast hstageStart
    exact hheight.trans hcast
  · intro y hy
    have hiw : RHSpine.IntegerWindow (start stage) y :=
      integerWindow_of_rpow_window hone hy
    have hpow := hstage y hiw
    have hy1 : 1 ≤ y := by
      have hm1 : (1 : ℝ) ≤ start stage := by exact_mod_cast hone
      exact hm1.trans hy.1
    have hgrowth :
        Formalism.Gz y ≤ y ^ oddExponent (RHSpine.stageQ shift stage) :=
      (oddPower_le_iff_le_rpow (by linarith)
        (RHSpine.stageQ shift stage)).1 hpow
    exact hgrowth.trans
      (Real.rpow_le_rpow_of_exponent_le hy1 (le_of_lt hexponent))

end RHSpine.Bridge0
