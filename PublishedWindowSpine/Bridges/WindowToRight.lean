import PublishedWindowSpine.Nodes

/-!
# Bridge B₁: zeta window gain to right-half-plane nonvanishing

Exact signature:
  ZetaWindowGain → RightHalfPlaneZeroFree
-/

set_option autoImplicit false
noncomputable section

open Complex DirichletCharacter
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain

namespace PublishedWindowSpine

/-- B₁ candidate cut from the published zeta-only zero-free adapter. -/
theorem zetaWindowGain_to_rightHalfPlaneZeroFree :
    ZetaWindowGain → RightHalfPlaneZeroFree := by
  intro h
  have hz : ZeroFreeOn (fun ψ : PChar => ψ = PChar.one) :=
    zeroFreeOn_of_tiedWin_cyc
      (Fam := FamP)
      (core := fun Fm => Fm.toFamCore)
      (Tied := fun Fm => ChainTied Fm)
      (la := (3 : ℝ) / 2)
      (by norm_num)
      (fun ψ hψ => by
        subst ψ
        exact UpperTheory.Comparison₂.level_gm_le_on_family_scales _)
      (fun ψ hψ => by
        subst ψ
        exact UpperTheory.Comparison₂.formB _)
      (fun ψ hψ => by
        subst ψ
        exact h)
  intro s hs _hs1
  have hL := hz PChar.one rfl s hs
  simpa [PChar.one, LFunction_modOne_eq] using hL

end PublishedWindowSpine
