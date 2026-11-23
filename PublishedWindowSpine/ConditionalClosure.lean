import PublishedWindowSpine.Nodes

/-!
# Conditional published-window spine closure

This module composes the source producer interface and three Bridge signatures.
It proves none of the source/Bridge obligations.
-/

set_option autoImplicit false

namespace PublishedWindowSpine

/-- Conditional closure from the entry node P₀. -/
theorem conditional_spine_closure
    (b0 : SourceBundle → ZetaWindowGain)
    (b1 : ZetaWindowGain → RightHalfPlaneZeroFree)
    (b2 : RightHalfPlaneZeroFree → _root_.RiemannHypothesis) :
    SourceBundle → _root_.RiemannHypothesis := by
  intro h0
  exact b2 (b1 (b0 h0))

/-- Conditional root closure once an unconditional source producer is supplied. -/
theorem conditional_root_closure
    (seed : SourceBundle)
    (b0 : SourceBundle → ZetaWindowGain)
    (b1 : ZetaWindowGain → RightHalfPlaneZeroFree)
    (b2 : RightHalfPlaneZeroFree → _root_.RiemannHypothesis) :
    _root_.RiemannHypothesis :=
  conditional_spine_closure b0 b1 b2 seed

end PublishedWindowSpine
