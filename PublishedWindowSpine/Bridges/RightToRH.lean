import PublishedWindowSpine.Nodes

/-!
# Bridge B₂: right-half-plane nonvanishing to literal Mathlib RH

Exact signature:
  RightHalfPlaneZeroFree → _root_.RiemannHypothesis
-/

set_option autoImplicit false

namespace PublishedWindowSpine

/-- B₂ candidate using the pinned published reflection theorem. -/
theorem rightHalfPlaneZeroFree_to_rh :
    RightHalfPlaneZeroFree → _root_.RiemannHypothesis := by
  intro h
  exact Formalism.VW.rh_of_right h

end PublishedWindowSpine
