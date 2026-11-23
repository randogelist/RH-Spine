import Local_spine.Core

/-!
# Conditional endpoints for a local chain

Each theorem composes only a consecutive prefix of exact local bridge types.
-/

-- WARMBASE_FAST_BENCHMARK_v1: one-line source amendment.
set_option autoImplicit false

namespace Local_spine

namespace Chain

variable (C : Chain)

theorem conditional_A1
    (h01 : C.Bridge01) :
    C.A0 → C.A1 :=
  h01

theorem conditional_A2
    (h01 : C.Bridge01)
    (h12 : C.Bridge12) :
    C.A0 → C.A2 := by
  intro h0
  exact h12 (h01 h0)

theorem conditional_A3
    (h01 : C.Bridge01)
    (h12 : C.Bridge12)
    (h23 : C.Bridge23) :
    C.A0 → C.A3 := by
  intro h0
  exact h23 (h12 (h01 h0))

theorem conditional_A4
    (h01 : C.Bridge01)
    (h12 : C.Bridge12)
    (h23 : C.Bridge23)
    (h34 : C.Bridge34) :
    C.A0 → C.A4 := by
  intro h0
  exact h34 (h23 (h12 (h01 h0)))

theorem conditional_RH
    (h01 : C.Bridge01)
    (h12 : C.Bridge12)
    (h23 : C.Bridge23)
    (h34 : C.Bridge34)
    (h45 : C.Bridge45) :
    C.A0 → _root_.RiemannHypothesis := by
  intro h0
  exact h45 (h34 (h23 (h12 (h01 h0))))

theorem conditional_A5
    (h01 : C.Bridge01)
    (h12 : C.Bridge12)
    (h23 : C.Bridge23)
    (h34 : C.Bridge34)
    (h45 : C.Bridge45) :
    C.A0 → C.A5 :=
  C.conditional_RH h01 h12 h23 h34 h45

end Chain

end Local_spine
