import Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG
import Development.AutomorphicArithmetic.CharacterBoxes.SupplyChi
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.ShapeOf
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.TopShape
import PNTCertificate.ZetaOnlyCore

set_option autoImplicit false
noncomputable section

open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain
open GlobalTheory.EX GlobalTheory.Fc

namespace PNTCertificate.ZetaOnly

/-- A `TopG` realization and trivial-character host supply yield exactly the
single zeta window needed by the provider. -/
theorem windowGain_of_topG
    (hTop : UpperTheory.Top.TopG)
    (hSupply : HostExW
      ((3 : ℝ) / 2) (UpperTheory.Top.GChi PChar.one).req) :
    WindowGain := by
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

/-- The release-style inputs are specialized to the trivial character before
zero-freeness is requested.  No `EveryCharacter` conclusion is constructed. -/
theorem windowGain_of_altPlugInputs
    (hG : GlobalTheory.GLq.Green)
    (hV : UpperTheory.Top.VWin)
    (h : Nonempty
      (HypsAlt (fun 𝒞 => Closed 𝒞 fun Fm _ => LinkN Fm)
        DefiniteSideCondition)) :
    WindowGain := by
  obtain ⟨hh⟩ := h
  apply windowGain_of_topG
  · exact GlobalTheory.Fc.forall_goal_of_shape_of_hyps _ _ _ _
      (UpperTheory.Top.shape_closed_link_n_of_green hG) trivial trivial hh
  · exact UpperTheory.Top.supplyChi PChar.one (hV PChar.one)

end PNTCertificate.ZetaOnly
