import Formalism.SharpRestriction.RamificationFrobenius.TotientGaloisClasses.TopWin
import Development.AutomorphicArithmetic.PrimitiveCosets.LevelGmLeOnFamilyScales
import Development.AutomorphicArithmetic.PrimitiveCosets.Imports

set_option autoImplicit false
noncomputable section

open Complex DirichletCharacter
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain

namespace PNTCertificate.ZetaOnly

/-- The one quantitative published coordinate retained for the zeta function. -/
def WindowGain : Prop :=
  ChebyshevInequalityAtWindowScale
    (Fam := FamP)
    (core := fun Fm => Fm.toFamCore)
    (Tied := fun Fm => ChainTied Fm)
    ((3 : ℝ) / 2)
    (Level.cyc PChar.one)

/-- Zeta-specialized zero-freeness before any RH or all-character endpoint. -/
theorem rightZeroFree_of_windowGain
    (h : WindowGain) :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 := by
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

end PNTCertificate.ZetaOnly
