import Spine.Bridge2

/-!
# Bridge 2 exact endpoint and axiom audit surface
-/

#check RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree
#print RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree
#print axioms RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree

example :
    RHSpine.AllThetaZetaZeroFree →
    RHSpine.RightHalfPlaneZeroFree :=
  RHSpine.allThetaZetaZeroFree_to_rightHalfPlaneZeroFree
