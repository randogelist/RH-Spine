import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.EveryCharacterOfLiteratureOfVWin
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.SiegelEisensteinSecondTermHypotheses
import Development.AutomorphicArithmetic.AutomorphicVarieties.ModularityArgument.ThresholdArguments.DenseThresholdCases.VwinOfRow
import Development.AutomorphicArithmetic.Foundations.LocalLanglands.LocalCentralUnits.RecTExists
import Development.AutomorphicArithmetic.Foundations.GaloisRepresentations.IntegralStructures.RowSrc
import PNTCertificate.ZetaOnlyInputs

set_option autoImplicit false
noncomputable section

namespace PNTCertificate.ZetaOnly

/-- The exact theta/local-matching package used by the release already yields
the zeta quantitative window; no all-character theorem is requested. -/
theorem windowGain_of_thetaInputs
    (P : GlobalTheory.Fc.S0.UnitaryGroupThirdPlaceHypotheses)
    (F : GlobalTheory.FunPr.ThetaLocalInputs)
    (hA : GlobalTheory.IndefiniteRowSideFullHecke.WeilTensorModels.ThetaIntegralsAgree)
    (hM : GlobalTheory.IndefiniteRowSideFullHecke.WeilTensorModels.LocalMatching)
    (hX : GlobalTheory.CovTop.CovolumeBoundOfX)
    (hL : UpperTheory.Zero.LLC.RecTExists)
    (hV : UpperTheory.Top.VWin) :
    WindowGain := by
  apply windowGain_of_altPlugInputs
  · exact GlobalTheory.GreenBridge.green_of_regular
      P.greenRegularCharacters
  · exact hV
  · exact UpperTheory.Lit.nonempty_hyps_definite_side_of_closed_bound
      P F hA hM hX hL fun cDep =>
        UpperTheory.N.boundAtTwoThree_linked_of_recT
          P.nLink
          (GlobalTheory.Mem.Top.Bl.parametersOfDependence hL cDep)

/-- The published literature bundle is projected only far enough to construct
the trivial-character zeta window. -/
theorem windowGain_of_literature_of_vWin
    (O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements)
    (hV : UpperTheory.Top.VWin) :
    WindowGain := by
  apply windowGain_of_thetaInputs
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

/-- Premise-free zeta window, specialized before the zero-free step. -/
theorem publishedWindowGain : WindowGain := by
  let hrow :=
    UpperTheory.Gal.Int.galoisLocalGlobalStrong_recParameter
  let O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements :=
    ⟨hrow, UpperTheory.Zero.LLC.recTExists, hrow⟩
  exact windowGain_of_literature_of_vWin O
    (UpperTheory.One.vwin_of_row hrow)

/-- The sole theorem exported to the HVR consumer. -/
theorem publishedRightZeroFree :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 :=
  rightZeroFree_of_windowGain publishedWindowGain

end PNTCertificate.ZetaOnly
