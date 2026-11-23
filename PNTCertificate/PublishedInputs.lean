import Development.AutomorphicArithmetic.CharacterBoxes.EveryCharacter
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.TopPlug
import PNTCertificate.Extraction

/-!
# Quantitative extraction from the published character-box inputs

SOURCE_ONLY candidate. No local Lean, Lake, kernel, or checker execution was
used while preparing this file.

The published character-box theorems package their quantitative constructions
directly into zero-freeness. This module stops one layer earlier and returns the
zeta-specialized `ChebyshevInequalityAtWindowScale` proposition itself.
-/

set_option autoImplicit false
noncomputable section

open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain
open GlobalTheory.EX GlobalTheory.Fc

namespace PNTCertificate

/-- `TopG` and the trivial-character host supply produce the exact zeta-only
window gain used by the arithmetic extraction. -/
theorem zetaWindowGain_of_topG
    (hTop : UpperTheory.Top.TopG)
    (hSupply : HostExW
      ((3 : ℝ) / 2) (UpperTheory.Top.GChi PChar.one).req) :
    ZetaWindowGain := by
  obtain ⟨eD, eL, ε₁, hε₁, hfamilies⟩ :=
    hTop ((3 : ℝ) / 2) (UpperTheory.Top.GChi PChar.one)
      (by norm_num) hSupply
      (UpperTheory.Top.hypV_of_cls PChar.one ((3 : ℝ) / 2))
  refine ⟨eD, eL, ε₁, hε₁, ?_⟩
  intro ε hε0 hεlt
  obtain ⟨Fm, hcls, hTied⟩ := hfamilies ε hε0 hεlt
  exact ⟨Fm,
    UpperTheory.Top.eFamC_of_cls PChar.one ((3 : ℝ) / 2) Fm hcls,
    hcls.1,
    hTied⟩

/-- The older three-input character-box package already suffices for the
quantitative zeta cut. -/
theorem zetaWindowGain_of_plugInputs
    (hG : GlobalTheory.GLq.Green)
    (hV : UpperTheory.Top.VWin)
    (h : Nonempty
      (Hyps (fun 𝒞 => Closed 𝒞 fun Fm _ => LinkN Fm) DRS)) :
    ZetaWindowGain := by
  obtain ⟨hh⟩ := h
  apply zetaWindowGain_of_topG
  · exact GlobalTheory.Fc.shape_of _ _ _ _
      (UpperTheory.Top.shapeWin hG) trivial trivial hh
  · exact UpperTheory.Top.supplyChi PChar.one (hV PChar.one)

/-- The `HypsAlt` package used by the published release likewise yields the
same zeta-only quantitative cut before the release invokes zero-freeness. -/
theorem zetaWindowGain_of_altPlugInputs
    (hG : GlobalTheory.GLq.Green)
    (hV : UpperTheory.Top.VWin)
    (h : Nonempty
      (HypsAlt (fun 𝒞 => Closed 𝒞 fun Fm _ => LinkN Fm)
        DefiniteSideCondition)) :
    ZetaWindowGain := by
  obtain ⟨hh⟩ := h
  apply zetaWindowGain_of_topG
  · exact GlobalTheory.Fc.forall_goal_of_shape_of_hyps _ _ _ _
      (UpperTheory.Top.shape_closed_link_n_of_green hG) trivial trivial hh
  · exact UpperTheory.Top.supplyChi PChar.one (hV PChar.one)

/-- Older published character-box inputs reach the diagonal arithmetic stream
without passing through the published zero-free theorem. -/
theorem diagonalIntegerWindows_of_plugInputs
    (hG : GlobalTheory.GLq.Green)
    (hV : UpperTheory.Top.VWin)
    (h : Nonempty
      (Hyps (fun 𝒞 => Closed 𝒞 fun Fm _ => LinkN Fm) DRS)) :
    DiagonalIntegerWindows :=
  diagonalIntegerWindows_of_zetaWindowGain
    (zetaWindowGain_of_plugInputs hG hV h)

/-- Release-style `HypsAlt` inputs reach the same arithmetic stream. -/
theorem diagonalIntegerWindows_of_altPlugInputs
    (hG : GlobalTheory.GLq.Green)
    (hV : UpperTheory.Top.VWin)
    (h : Nonempty
      (HypsAlt (fun 𝒞 => Closed 𝒞 fun Fm _ => LinkN Fm)
        DefiniteSideCondition)) :
    DiagonalIntegerWindows :=
  diagonalIntegerWindows_of_zetaWindowGain
    (zetaWindowGain_of_altPlugInputs hG hV h)

end PNTCertificate
