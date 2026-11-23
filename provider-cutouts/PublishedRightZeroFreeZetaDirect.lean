import PNTCertificate.PublishedLiterature
import PNTCertificate.PublishedCut

set_option autoImplicit false
noncomputable section

namespace RHSpine.PublishedProvider

/-- Premise-free zeta-only output of the published source graph.

Unlike the `EveryCharacter` specialization, this theorem specializes to the
trivial-character zeta window before asking for zero-freeness. It does not
invoke `UpperTheory.FinalTheorems.everyCharacter` or any published RH theorem.
-/
theorem publishedRightZeroFreeZetaDirect :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 :=
  PNTCertificate.zeta_ne_zero_right_of_windowGain
    PNTCertificate.publishedZetaWindowGain

#print RHSpine.PublishedProvider.publishedRightZeroFreeZetaDirect
#print axioms RHSpine.PublishedProvider.publishedRightZeroFreeZetaDirect

end RHSpine.PublishedProvider
