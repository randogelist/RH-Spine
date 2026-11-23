import Spine.Bridge1
import Spine.Bridge2
import Bridges.RHPZeroFreeToRH

/-!
# Downstream partial merge: A1 -> RH

This composes exactly the frozen B1, B2 and B3 theorem interfaces.
No AdmissionAnchor, certificate, or additional mathematical premise is used.
-/

set_option autoImplicit false

namespace RHSpine

theorem allThetaZetaZeroFree_to_rh :
    AllThetaZetaZeroFree → _root_.RiemannHypothesis := by
  intro h
  exact rightHalfPlaneZeroFree_to_rh
    (allThetaZetaZeroFree_to_rightHalfPlaneZeroFree h)

theorem cofinalCriticalRieszWindows_to_rh :
    CofinalCriticalRieszWindows → _root_.RiemannHypothesis := by
  intro h
  exact allThetaZetaZeroFree_to_rh
    (Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree h)

end RHSpine
