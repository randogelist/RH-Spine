import Spine.Nodes
import Formalism.GammaFactorNonvanishing.RhOfRight

/-!
# Bridge B3: right-half-plane zeta zero-freeness -> literal Mathlib RH

Exact Bridge signature only. No certificate premise and no additional
mathematical hypothesis.
-/

set_option autoImplicit false

namespace RHSpine

theorem rightHalfPlaneZeroFree_to_rh :
    RightHalfPlaneZeroFree → _root_.RiemannHypothesis := by
  intro h
  exact Formalism.VW.rh_of_right h

end RHSpine

#check RHSpine.RightHalfPlaneZeroFree
#check RHSpine.rightHalfPlaneZeroFree_to_rh
#print RHSpine.rightHalfPlaneZeroFree_to_rh
#print axioms RHSpine.rightHalfPlaneZeroFree_to_rh

example :
    RHSpine.RightHalfPlaneZeroFree → _root_.RiemannHypothesis :=
  RHSpine.rightHalfPlaneZeroFree_to_rh
