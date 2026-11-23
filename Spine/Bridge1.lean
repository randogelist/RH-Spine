import Spine.Nodes
import Development.AutomorphicArithmetic.DedekindLFunctions.LandauTheorems.ZeroFreeOfRpowWindow
import Development.AutomorphicArithmetic.PrimitiveCosets.GzEq

/-!
# Bridge 1: cofinal critical Riesz windows to all-theta zeta zero-freeness

Exact top-level target:

  CofinalCriticalRieszWindows → AllThetaZetaZeroFree

All published Landau/family machinery is internal to this Bridge.
No certificate or Admission assumption is used.
-/

set_option autoImplicit false
noncomputable section

open Complex Set DirichletCharacter
open Formalism.HC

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
  have hbridge : Formalism.Gz y = Deduction.G y :=
    (UpperTheory.Comparison₂.Gz_eq y).1.trans
      (UpperTheory.Comparison₂.Gz_eq y).2
  exact hfamily.trans hbridge.symm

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
      simpa [show (1 : ℝ) + 1 / 3 = 4 / 3 by norm_num] using hy
    rw [zetaFamily_gm_eq_gz, one_mul]
    exact hbound y hy'
  intro s hs _hs1
  exact zeta_ne_zero_of_family_zeroFree hzero hs

end RHSpine.Bridge1
