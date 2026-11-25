import Development.AutomorphicArithmetic.CharacterBoxes.MainConclusion

set_option autoImplicit false
noncomputable section

namespace RHSpine.PublishedProvider

/-- Premise-free zeta-only output of the published proof.

This deliberately uses the published closed `EveryCharacter` theorem and its
zeta specialization, but does not invoke the published RH theorem. -/
theorem publishedRightZeroFree :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 :=
  UpperTheory.zeta_ne_zero_of_everyCharacter
    UpperTheory.FinalTheorems.everyCharacter

#print RHSpine.PublishedProvider.publishedRightZeroFree
#print axioms RHSpine.PublishedProvider.publishedRightZeroFree

end RHSpine.PublishedProvider
