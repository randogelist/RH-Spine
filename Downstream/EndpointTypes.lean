import Downstream.Closure

/-!
# Downstream A2 -> RH exact type and axiom audit
-/

#check RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree
#check RHSpine.rightHalfPlaneZeroFree_to_rh
#check RHSpine.allThetaZetaZeroFree_to_rh

#print RHSpine.allThetaZetaZeroFree_to_rh
#print axioms RHSpine.allThetaZetaZeroFree_to_rh

example :
    RHSpine.AllThetaZetaZeroFree →
      _root_.RiemannHypothesis :=
  RHSpine.allThetaZetaZeroFree_to_rh
