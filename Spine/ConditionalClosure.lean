import Spine.Nodes

/-!
# Conditional Proof Spine closure

Main Goal 1 A-tier target. This file only composes the four Bridge signatures.
It proves none of the Bridges.
-/

set_option autoImplicit false

namespace RHSpine

theorem conditional_spine_closure
    (h01 : AdmissionAnchor → CofinalCriticalRieszWindows)
    (h12 : CofinalCriticalRieszWindows → AllThetaZetaZeroFree)
    (h23 : AllThetaZetaZeroFree → RightHalfPlaneZeroFree)
    (h34 : RightHalfPlaneZeroFree → _root_.RiemannHypothesis) :
    AdmissionAnchor → _root_.RiemannHypothesis := by
  intro h0
  exact h34 (h23 (h12 (h01 h0)))

end RHSpine
