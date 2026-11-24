import PNTCertificate.ZetaOnlyPublished
import Spine.MinimalZetaHVR.RightZeroFreeToH00

set_option autoImplicit false
noncomputable section

namespace RHSpine.MinimalZetaHVR

/-- Premise-free final composition through the single HVR node `H00`. -/
theorem publishedRH_via_minimalHVR :
    _root_.RiemannHypothesis :=
  RH_HilbertLimit.TwoRoutes.nativeRH_of_H00_route_one
    (H00_of_rightZeroFree
      PNTCertificate.ZetaOnly.publishedRightZeroFree)

#print RHSpine.MinimalZetaHVR.publishedRH_via_minimalHVR
#print axioms RHSpine.MinimalZetaHVR.publishedRH_via_minimalHVR

end RHSpine.MinimalZetaHVR
