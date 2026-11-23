import Local_spine.ConditionalEndpoints

/-!
# Root conditional composition for the local SOLOBOLO chain
-/

set_option autoImplicit false

namespace Local_spine

theorem conditional_local_spine_closure
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34)
    (h45 : Bridge45) :
    A0 → _root_.RiemannHypothesis :=
  conditional_RH h01 h12 h23 h34 h45

end Local_spine
