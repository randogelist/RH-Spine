import Local_spine.ConditionalEndpoints

/-!
# Root composition endpoint for Local_spine
-/

set_option autoImplicit false

namespace Local_spine

theorem conditional_local_spine_closure
    (C : Chain)
    (h01 : C.Bridge01)
    (h12 : C.Bridge12)
    (h23 : C.Bridge23)
    (h34 : C.Bridge34)
    (h45 : C.Bridge45) :
    C.A0 → _root_.RiemannHypothesis :=
  C.conditional_RH h01 h12 h23 h34 h45

end Local_spine
