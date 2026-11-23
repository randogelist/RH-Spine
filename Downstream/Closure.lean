import Spine.Bridge2
import Bridges.RHPZeroFreeToRH

/-!
# Downstream partial merge: A2 -> RH

This composes exactly the frozen B2 and B3 theorem interfaces.
It does not involve A0, A1, a certificate, or any new mathematical premise.
-/

set_option autoImplicit false

namespace RHSpine

theorem allThetaZetaZeroFree_to_rh :
    AllThetaZetaZeroFree → _root_.RiemannHypothesis := by
  intro h
  exact rightHalfPlaneZeroFree_to_rh
    (allThetaZetaZeroFree_to_rightHalfPlaneZeroFree h)

end RHSpine
