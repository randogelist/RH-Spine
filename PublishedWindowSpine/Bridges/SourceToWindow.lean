import PublishedWindowSpine.Nodes

/-!
# Bridge B₀: published source bundle to zeta window gain

Exact signature:
  SourceBundle → ZetaWindowGain

The proof bodies are cut from the pinned published-source extraction. No
admission checker or final RH declaration is imported.
-/

set_option autoImplicit false
noncomputable section

open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain
open GlobalTheory.EX GlobalTheory.Fc

namespace PublishedWindowSpine

/-- TopG and the trivial-character host supply produce the zeta-only window
statement. -/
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

/-- The release-style HypsAlt package yields the same zeta-only quantitative
cut before any zero-free theorem is invoked. -/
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

/-- Exact theta/local-matching inputs yield the zeta-only window gain. -/
theorem zetaWindowGain_of_thetaInputs
    (P : GlobalTheory.Fc.S0.UnitaryGroupThirdPlaceHypotheses)
    (F : GlobalTheory.FunPr.ThetaLocalInputs)
    (hA : GlobalTheory.IndefiniteRowSideFullHecke.WeilTensorModels.ThetaIntegralsAgree)
    (hM : GlobalTheory.IndefiniteRowSideFullHecke.WeilTensorModels.LocalMatching)
    (hX : GlobalTheory.CovTop.CovolumeBoundOfX)
    (hL : UpperTheory.Zero.LLC.RecTExists)
    (hV : UpperTheory.Top.VWin) :
    ZetaWindowGain := by
  apply zetaWindowGain_of_altPlugInputs
  · exact GlobalTheory.GreenBridge.green_of_regular
      P.greenRegularCharacters
  · exact hV
  · exact UpperTheory.Lit.nonempty_hyps_definite_side_of_closed_bound
      P F hA hM hX hL fun cDep =>
        UpperTheory.N.boundAtTwoThree_linked_of_recT
          P.nLink
          (GlobalTheory.Mem.Top.Bl.parametersOfDependence hL cDep)

/-- The published literature record and VWin input yield the quantitative cut. -/
theorem zetaWindowGain_of_literature_of_vWin
    (O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements)
    (hV : UpperTheory.Top.VWin) :
    ZetaWindowGain := by
  apply zetaWindowGain_of_thetaInputs
  · exact UpperTheory.LiteratureTheorems.published_results_eigen O
  · exact UpperTheory.LiteratureTheorems.published_results_first O
  · exact
      (UpperTheory.LiteratureTheorems.theta_integrals_agree_and_local_matching_of_literature O).1
  · exact
      (UpperTheory.LiteratureTheorems.theta_integrals_agree_and_local_matching_of_literature O).2
  · exact SelfIntersectionVolumeEstimates.topCovolSlim2_use_alt_alt
      (UpperTheory.LiteratureTheorems.resolution_char_zero_of_literature O)
      (UpperTheory.LiteratureTheorems.principalisation_char_zero_of_literature O)
      (UpperTheory.LiteratureTheorems.poincare_lelong_inv_of_literature O)
      PositivityTheory.Pf1.HilbertSamuelMoriwaki.hsUse_outright
      PositivityTheory.Pf1.HilbertSamuelMoriwaki.moriwakiBig_outright
      (UpperTheory.LiteratureTheorems.fargues_exact_of_literature O)
      (UpperTheory.LiteratureTheorems.zarhin_statement O)
      (UpperTheory.LiteratureTheorems.nef_rr_of_literature O)
      (UpperTheory.LiteratureTheorems.siegel_toroidal_integral_of_literature O)
      (UpperTheory.LiteratureTheorems.toroidal_for_fan_ks_of_literature O)
      (UpperTheory.LiteratureTheorems.semi_abelian_lie_seminegative_of_literature O)
      (UpperTheory.LiteratureTheorems.point_separation_pair_of_literature O)
      (UpperTheory.LiteratureTheorems.ar_degree_of_literature O)
      (UpperTheory.LiteratureTheorems.published_results_arithmetic O)
      (UpperTheory.LiteratureTheorems.grothendieck_deformation_of_literature O)
  · exact UpperTheory.LiteratureTheorems.local_langlands_gl_recT_exists_of_literature O
  · exact hV

/-- B₀ candidate. -/
theorem sourceBundle_to_zetaWindowGain :
    SourceBundle → ZetaWindowGain := by
  rintro ⟨O, hV⟩
  exact zetaWindowGain_of_literature_of_vWin O hV

end PublishedWindowSpine
