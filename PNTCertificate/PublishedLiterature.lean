import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.EveryCharacterOfLiteratureOfVWin
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.SiegelEisensteinSecondTermHypotheses
import Development.AutomorphicArithmetic.AutomorphicVarieties.ModularityArgument.ThresholdArguments.DenseThresholdCases.VwinOfRow
import Development.AutomorphicArithmetic.Foundations.LocalLanglands.LocalCentralUnits.RecTExists
import Development.AutomorphicArithmetic.Foundations.GaloisRepresentations.IntegralStructures.RowSrc
import PNTCertificate.PublishedInputs

/-!
STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: main.publishedRH_via_diagonalPNT
route: MAIN/PUBLISHED_DIAGONAL_PNT
cutout: Cutouts/Main/PublishedRHViaDiagonalPNT.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/main.publishedRH_via_diagonalPNT.json
-/

/-!
# Unconditional published source input for the PNT cut

SOURCE_ONLY candidate. No local Lean, Lake, kernel, or checker execution was
used while preparing this file.

The published release assembles an `EveryCharacter` theorem from a row theorem,
a local-Langlands theorem, and a large named literature bundle. This module
feeds those same source theorems into the quantitative extraction developed in
this package, stopping first at `ZetaWindowGain` and then at the diagonal PNT
stream. It does not import `CharacterBoxes.MainConclusion`, `MainTheorems`, or
`Main` and does not invoke the release's final RH declaration.
-/

set_option autoImplicit false
noncomputable section

namespace PNTCertificate

/-- The exact theta/local-matching package used by the published release
already proves the zeta quantitative cut. -/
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

/-- Quantitative counterpart of the release theorem
`every_character_of_literature_of_vWin`: the same bundle yields the zeta
window gain before any zero-free conclusion is requested. -/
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

/-- Unconditional zeta-window gain extracted from the published source graph. -/
theorem publishedZetaWindowGain : ZetaWindowGain := by
  let hrow :=
    UpperTheory.Gal.Int.galoisLocalGlobalStrong_recParameter
  let O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements :=
    ⟨hrow, UpperTheory.Zero.LLC.recTExists, hrow⟩
  exact zetaWindowGain_of_literature_of_vWin O
    (UpperTheory.One.vwin_of_row hrow)

/-- Unconditional semantic diagonal PNT stream extracted from the published
source graph. This stream is noncomputable and is not finite witness data. -/
theorem publishedDiagonalIntegerWindows : DiagonalIntegerWindows :=
  diagonalIntegerWindows_of_zetaWindowGain publishedZetaWindowGain

/-- Re-expression of the published RH source through the zeta PNT arithmetic
cut. The remaining finite-certificate problem is to replace the noncomputable
stream by an accepted raw witness and checker-soundness theorem. -/
theorem publishedRH_via_diagonalPNT : _root_.RiemannHypothesis :=
  nativeRH_of_diagonalIntegerWindows publishedDiagonalIntegerWindows

end PNTCertificate
