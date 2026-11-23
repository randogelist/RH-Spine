import Spine.StructuralNodes
import Spine.TopLevel

/-!
# Conditional structural closure

Exact structural prefix:

  S0 -> S1 -> S2 -> AdmissionAnchor

The first theorem conditionally composes the structural prefix to the existing
AdmissionAnchor socket.

The second theorem conditionally composes the same prefix with the sealed
suffix contract:

  AdmissionAnchor -> _root_.RiemannHypothesis

No witness/checker premise is present.
-/

set_option autoImplicit false
noncomputable section

namespace RHSpine.Structural

/-- Conditional closure of the structural prefix into the preserved
AdmissionAnchor socket. -/
theorem conditional_anchor_closure
    (h01 : S0 → S1)
    (h12 : S1 → S2)
    (h2A : S2 → RHSpine.AdmissionAnchor) :
    S0 → RHSpine.AdmissionAnchor := by
  intro h0
  exact h2A (h12 (h01 h0))

/-- Conditional witness-free closure of the structural prefix through the
already sealed downstream contract. -/
theorem conditional_rh_closure
    (h01 : S0 → S1)
    (h12 : S1 → S2)
    (h2A : S2 → RHSpine.AdmissionAnchor)
    (hARH : RHSpine.SealedTopLevelContract) :
    S0 → _root_.RiemannHypothesis := by
  intro h0
  exact hARH (conditional_anchor_closure h01 h12 h2A h0)

end RHSpine.Structural
