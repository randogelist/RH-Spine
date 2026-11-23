import Bridges.RHPZeroFreeToRH

/-!
# B3 exact endpoint and axiom audit surface
-/

#check RHSpine.RightHalfPlaneZeroFree
#check RHSpine.rightHalfPlaneZeroFree_to_rh
#print RHSpine.rightHalfPlaneZeroFree_to_rh
#print axioms RHSpine.rightHalfPlaneZeroFree_to_rh

example :
    RHSpine.RightHalfPlaneZeroFree →
      _root_.RiemannHypothesis :=
  RHSpine.rightHalfPlaneZeroFree_to_rh
