import Spine.StructuralBridges
import Mathlib.NumberTheory.LSeries.RiemannZeta
import Mathlib.Analysis.Complex.SqrtDeriv

set_option autoImplicit false
noncomputable section

namespace RHSpine.Local.ActualGP

abbrev Source : Prop := RHSpine.Structural.S0
abbrev WindowGain : Prop := PNTCertificate.ZetaWindowGain

def RightZeroFree : Prop :=
  ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0

noncomputable def actualMathlibXi (s : ℂ) : ℂ :=
  (1 + s * (s - 1) * completedRiemannZeta₀ s) / 2

noncomputable def actualMathlibCenteredXi (w : ℂ) : ℂ :=
  actualMathlibXi ((1 / 2 : ℂ) + w)

noncomputable def actualMathlibSlitTheta (z : ℂ) : ℂ :=
  actualMathlibCenteredXi (Complex.sqrt z)

noncomputable def cayleyImagMagnitude (a r : ℝ) : ℝ :=
  2 * Real.sqrt ((a * r) * (a * (1 - r)))

noncomputable def cayleyPointPlus (a r : ℝ) : ℂ :=
  Complex.mk (a * (1 - 2 * r)) (cayleyImagMagnitude a r)

noncomputable def cayleyPointMinus (a r : ℝ) : ℂ :=
  Complex.mk (a * (1 - 2 * r)) (-cayleyImagMagnitude a r)

noncomputable def actualMathlibGPEval (a r : ℝ) : Option ℂ :=
  let zp := cayleyPointPlus a r
  let zm := cayleyPointMinus a r
  if actualMathlibSlitTheta zp = 0 ∨ actualMathlibSlitTheta zm = 0 then
    none
  else
    some ((4 * (a : ℂ)) *
      ((zm * (deriv actualMathlibSlitTheta zm / actualMathlibSlitTheta zm) -
        zp * (deriv actualMathlibSlitTheta zp / actualMathlibSlitTheta zp)) /
       (zm - zp)))

def ActualMathlibGPRegular : Prop :=
  ∀ a r : ℝ, 0 < a → 0 < r → r < 1 →
    actualMathlibGPEval a r ≠ none

abbrev Root : Prop := _root_.RiemannHypothesis

abbrev G0 : Prop := Source
abbrev G1 : Prop := WindowGain
abbrev G2 : Prop := RightZeroFree
abbrev G3 : Prop := ActualMathlibGPRegular
abbrev G4 : Prop := Root

abbrev B0 : Prop := G0 → G1
abbrev B1 : Prop := G1 → G2
abbrev B2 : Prop := G2 → G3
abbrev B3 : Prop := G3 → G4

end RHSpine.Local.ActualGP
