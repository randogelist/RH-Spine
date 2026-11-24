import PNTCertificate.ZetaOnlyPublished

set_option autoImplicit false
noncomputable section

namespace RHSpine.PublishedProvider

/-- Premise-free zeta-only provider.  The public endpoint does not expose the
published all-character theorem, RH theorem, diagonal PNT stream, or any
certificate/admission object. -/
theorem publishedRightZeroFreeZetaMinimal :
    ∀ s : ℂ,
      (1 : ℝ) / 2 < s.re →
      s ≠ 1 →
      riemannZeta s ≠ 0 :=
  PNTCertificate.ZetaOnly.publishedRightZeroFree

#print RHSpine.PublishedProvider.publishedRightZeroFreeZetaMinimal
#print axioms RHSpine.PublishedProvider.publishedRightZeroFreeZetaMinimal

end RHSpine.PublishedProvider
