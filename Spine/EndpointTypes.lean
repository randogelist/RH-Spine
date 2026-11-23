import Spine.ConditionalClosure

/-!
# Exact endpoint surface for the conditional spine

This file is intended for source-matched external type and axiom auditing.
-/

open RHSpine

#check RHSpine.AdmissionAnchor
#check RHSpine.CofinalCriticalRieszWindows
#check RHSpine.AllThetaZetaZeroFree
#check RHSpine.RightHalfPlaneZeroFree
#check RHSpine.conditional_spine_closure
#print RHSpine.conditional_spine_closure
#print axioms RHSpine.conditional_spine_closure

example :
    (RHSpine.AdmissionAnchor → RHSpine.CofinalCriticalRieszWindows) →
    (RHSpine.CofinalCriticalRieszWindows → RHSpine.AllThetaZetaZeroFree) →
    (RHSpine.AllThetaZetaZeroFree → RHSpine.RightHalfPlaneZeroFree) →
    (RHSpine.RightHalfPlaneZeroFree → _root_.RiemannHypothesis) →
    RHSpine.AdmissionAnchor →
    _root_.RiemannHypothesis :=
  RHSpine.conditional_spine_closure
