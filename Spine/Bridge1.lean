import Spine.Nodes
import Development.AutomorphicArithmetic.DedekindLFunctions.LandauTheorems.ZeroFreeOfRpowWindow

/-!
# Bridge 1: cofinal critical Riesz windows to all-theta zeta zero-freeness

Exact top-level target:

  CofinalCriticalRieszWindows → AllThetaZetaZeroFree

All Landau/family machinery and the scalar adapter are proved internally to
this Bridge. No certificate, Admission assumption, or later Spine node is used.
-/

set_option autoImplicit false
noncomputable section

open Complex Set DirichletCharacter

namespace RHSpine.Bridge1

/-- The one-element character family containing only the trivial character
modulo one, with coefficient one. -/
def zetaFamily : Deduction.CharFamily where
  ι := Unit
  fin := inferInstance
  N := fun _ => 1
  nz := fun _ => inferInstance
  χ := fun _ => (1 : DirichletCharacter ℂ 1)
  a := fun _ => 1
  a_pos := fun _ => one_pos
  adm := fun _ => Or.inl rfl

/-- Direct scalar adapter: the published scalar Formalism.Gz is exactly
Deduction.G. This proof uses only their definitions and finite-sum support. -/
theorem formalismGz_eq_deductionG (y : ℝ) :
    Formalism.Gz y = Deduction.G y := by
  have hsum :
      ∑ n ∈ Finset.Icc 1 ⌊y⌋₊,
          ArithmeticFunction.vonMangoldt n * (y / (n : ℝ) - 1)
        =
      ∑ n ∈ Finset.Icc 1 ⌊y⌋₊,
          ArithmeticFunction.vonMangoldt n * max (y / (n : ℝ) - 1) 0 := by
    apply Finset.sum_congr rfl
    intro n hn
    rw [Finset.mem_Icc] at hn
    have hn1 : (1 : ℝ) ≤ n := by exact_mod_cast hn.1
    have hy : (n : ℝ) ≤ y := by
      have hk : 0 < ⌊y⌋₊ :=
        lt_of_lt_of_le Nat.zero_lt_one (le_trans hn.1 hn.2)
      have hy0 : 0 ≤ y := by
        by_contra hneg
        push_neg at hneg
        rw [Nat.floor_eq_zero.2 (lt_trans hneg zero_lt_one)] at hk
        exact lt_irrefl 0 hk
      exact le_trans (by exact_mod_cast hn.2) (Nat.floor_le hy0)
    have hpos : (0 : ℝ) < n := by linarith
    have hnonneg : 0 ≤ y / (n : ℝ) - 1 := by
      rw [sub_nonneg, le_div_iff₀ hpos, one_mul]
      exact hy
    rw [max_eq_left hnonneg]
  have hre :
      (Deduction.ramp (fun _ => 1) y).re =
        ∑ n ∈ Finset.Icc 1 ⌊y⌋₊,
          ArithmeticFunction.vonMangoldt n * max (y / (n : ℝ) - 1) 0 := by
    have hsub : Finset.Icc 1 ⌊y⌋₊ ⊆ Finset.range (⌊y⌋₊ + 1) := by
      intro n hn
      rw [Finset.mem_Icc] at hn
      rw [Finset.mem_range]
      omega
    rw [Finset.sum_subset hsub]
    · simp [Deduction.ramp, Complex.re_sum]
    · intro n hn hn'
      have h0 : n = 0 := by
        rw [Finset.mem_range] at hn
        rw [Finset.mem_Icc] at hn'
        omega
      subst h0
      simp
  simp only [Formalism.Gz, Formalism.Sz, Deduction.G]
  rw [hsum, hre]

/-- The singleton family majorant is exactly the scalar zeta Riesz majorant. -/
theorem zetaFamily_gm_eq_gz (y : ℝ) :
    Deduction.Gm zetaFamily y = Formalism.Gz y := by
  have hfamily : Deduction.Gm zetaFamily y = Deduction.G y := by
    have hone :
        (fun n : ℕ => (1 : DirichletCharacter ℂ 1) (n : ZMod 1)) =
          (fun _ : ℕ => (1 : ℂ)) := by
      funext n
      refine MulChar.one_apply ?_
      rw [ZMod.isUnit_iff_coprime]
      exact Nat.coprime_one_right n
    unfold Deduction.Gm zetaFamily
    rw [Fintype.sum_unique]
    simp [Deduction.Gchi, Deduction.G, hone]
  exact hfamily.trans (formalismGz_eq_deductionG y).symm

/-- Zero-freeness of the singleton family is actual Riemann-zeta nonvanishing. -/
theorem zeta_ne_zero_of_family_zeroFree
    {θ : ℝ} (h : Deduction.ZeroFree zetaFamily θ)
    {s : ℂ} (hs : θ < s.re) :
    riemannZeta s ≠ 0 := by
  have hL := h () s hs
  simpa [zetaFamily, LFunction_modOne_eq] using hL

/-- Bridge B1 with the exact frozen top-level signature and no extra premise. -/
theorem cofinalCriticalRieszWindows_to_allThetaZetaZeroFree :
    RHSpine.CofinalCriticalRieszWindows →
      RHSpine.AllThetaZetaZeroFree := by
  intro hwin
  intro θ hθhalf hθ1
  have hθ0 : 0 < θ := by linarith
  have hzero : Deduction.ZeroFree zetaFamily θ := by
    apply Deduction.zeroFree_of_rpow_window zetaFamily
      (θ := θ) (δ := (1 : ℝ) / 3) (C := 1)
      hθ0 hθ1 (by norm_num)
    intro Y₀
    obtain ⟨Y, hY, hbound⟩ := hwin θ hθhalf hθ1 Y₀
    refine ⟨Y, hY, ?_⟩
    intro y hy
    have hy' :
        y ∈ Set.Icc Y (Y ^ ((4 : ℝ) / 3)) := by
      constructor
      · exact hy.1
      · calc
          y ≤ Y ^ ((1 : ℝ) + 1 / 3) := hy.2
          _ = Y ^ ((4 : ℝ) / 3) := by norm_num
    rw [zetaFamily_gm_eq_gz, one_mul]
    exact hbound y hy'
  intro s hs _hs1
  exact zeta_ne_zero_of_family_zeroFree hzero hs

end RHSpine.Bridge1
