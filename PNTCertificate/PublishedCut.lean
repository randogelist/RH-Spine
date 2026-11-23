import Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG
import Formalism.GammaFactorNonvanishing.RhOfRight

/-!
# Zeta-only cut inside the published proof

SOURCE_ONLY candidate. No local Lean, Lake, kernel, or checker execution was
used while preparing this file.

This module isolates the published quantitative input below its final RH
statement. The cut is one Chebyshev-window proposition for the cyclic level of
the trivial character. The generic published Chebyshev and Landau adapters are
then reused to reach literal Mathlib RH.
-/

set_option autoImplicit false
noncomputable section

open Complex DirichletCharacter
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain

namespace PNTCertificate

/-- Zeta-only quantitative cut in the published window architecture. -/
def ZetaWindowGain : Prop :=
  ChebyshevInequalityAtWindowScale
    (Fam := FamP)
    (core := fun Fm => Fm.toFamCore)
    (Tied := fun Fm => ChainTied Fm)
    ((3 : ℝ) / 2)
    (Level.cyc PChar.one)

/-- The isolated zeta window gain excludes zeta zeros in the open right half
of the critical strip, without importing the published final RH theorem. -/
theorem zeta_ne_zero_right_of_windowGain
    (h : ZetaWindowGain) :
    ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0 := by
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

/-- Published zeta-window gain implies literal Mathlib RH. -/
theorem nativeRH_of_zetaWindowGain
    (h : ZetaWindowGain) :
    _root_.RiemannHypothesis := by
  exact Formalism.VW.rh_of_right
    (zeta_ne_zero_right_of_windowGain h)

end PNTCertificate
