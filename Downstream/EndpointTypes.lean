import Downstream.Closure

/-!
# Downstream A1 -> RH exact type and axiom audit
-/

#check RHSpine.Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree
#check RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree
#check RHSpine.rightHalfPlaneZeroFree_to_rh
#check RHSpine.cofinalCriticalRieszWindows_to_rh

#print RHSpine.cofinalCriticalRieszWindows_to_rh
#print axioms RHSpine.cofinalCriticalRieszWindows_to_rh

example :
    RHSpine.CofinalCriticalRieszWindows →
      _root_.RiemannHypothesis :=
  RHSpine.cofinalCriticalRieszWindows_to_rh
