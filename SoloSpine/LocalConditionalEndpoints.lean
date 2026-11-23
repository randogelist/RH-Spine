import SoloSpine.LocalChain

/-!
# Conditional endpoints of the local SOLOBOLO chain

These are prefix-composition endpoints.  Each theorem states exactly what is
reachable from A0 once a consecutive prefix of local bridge signatures is
available.  No bridge is proved here.

The final endpoint is literal Mathlib RH.
-/

set_option autoImplicit false

namespace SoloSpine.LocalChain

theorem conditional_A1
    (h01 : Bridge01) :
    A0 → A1 := h01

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

/-- Full local-chain conditional closure. -/
theorem conditional_RH
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34)
    (h45 : Bridge45) :
    A0 → _root_.RiemannHypothesis := by
  intro h0
  exact h45 (h34 (h23 (h12 (h01 h0))))

/-- Same closure with the terminal local node exposed explicitly. -/
theorem conditional_A5
    (h01 : Bridge01)
    (h12 : Bridge12)
    (h23 : Bridge23)
    (h34 : Bridge34)
    (h45 : Bridge45) :
    A0 → A5 :=
  conditional_RH h01 h12 h23 h34 h45

end SoloSpine.LocalChain
