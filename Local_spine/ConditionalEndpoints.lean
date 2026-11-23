import Local_spine.Bridges

/-!
# Conditional endpoints of the local chain

No bridge is discharged here.  These theorems only compose local bridge
signatures, exposing the exact endpoint reached by each consecutive prefix.
-/

set_option autoImplicit false

namespace Local_spine

theorem conditional_A1
    (h01 : Bridge01) :
    A0 → A1 :=
  h01

theorem conditional_A2
    (h01 : Bridge01)
    (h12 : Bridge12) :
    A0 → A2 := by
  intro h0
  exact h12 (h01 h0)

theorem conditional_A3
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23) :
    A0 → A3 := by
  intro h0
  exact h23 (h12 (h01 h0))

theorem conditional_A4
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34) :
    A0 → A4 := by
  intro h0
  exact h34 (h23 (h12 (h01 h0)))

theorem conditional_A5
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34)
    (h45 : Bridge45) :
    A0 → A5 := by
  intro h0
  exact h45 (h34 (h23 (h12 (h01 h0))))

theorem conditional_RH
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34)
    (h45 : Bridge45) :
    A0 → _root_.RiemannHypothesis :=
  conditional_A5 h01 h12 h23 h34 h45

end Local_spine
