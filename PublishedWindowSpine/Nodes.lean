import Development.AutomorphicArithmetic.CharacterBoxes.EveryCharacter
import Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.TopPlug
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.EveryCharacterOfLiteratureOfVWin
import Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.SiegelEisensteinSecondTermHypotheses
import Development.AutomorphicArithmetic.AutomorphicVarieties.ModularityArgument.ThresholdArguments.DenseThresholdCases.VwinOfRow
import Development.AutomorphicArithmetic.Foundations.LocalLanglands.LocalCentralUnits.RecTExists
import Development.AutomorphicArithmetic.Foundations.GaloisRepresentations.IntegralStructures.RowSrc
import Formalism.GammaFactorNonvanishing.RhOfRight

/-!
# Published-window direct spine nodes

This module defines only the top-level endpoints of the no-admission spine.
It does not import the local PNTCertificate extraction and does not invoke a
published final RH theorem.
-/

set_option autoImplicit false
noncomputable section

open Complex DirichletCharacter
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain
open GlobalTheory.EX GlobalTheory.Fc

namespace PublishedWindowSpine

/-- P₀: the exact published literature bundle together with the VWin input. -/
def SourceBundle : Prop :=
  ∃ O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements,
    UpperTheory.Top.VWin

/-- P₁: the zeta-only quantitative Chebyshev-window cut. -/
def ZetaWindowGain : Prop :=
  ChebyshevInequalityAtWindowScale
    (Fam := FamP)
    (core := fun Fm => Fm.toFamCore)
    (Tied := fun Fm => ChainTied Fm)
    ((3 : ℝ) / 2)
    (Level.cyc PChar.one)

/-- P₂: actual Riemann zeta is nonzero in the open right half critical strip. -/
def RightHalfPlaneZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

/-- P₃: literal Mathlib Riemann Hypothesis. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end PublishedWindowSpine
