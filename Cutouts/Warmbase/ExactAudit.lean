import Local_spine.ConditionalClosure

set_option autoImplicit false

#check Local_spine.Chain
#check Local_spine.Chain.A5
#check Local_spine.Chain.Bridge01
#check Local_spine.Chain.Bridge12
#check Local_spine.Chain.Bridge23
#check Local_spine.Chain.Bridge34
#check Local_spine.Chain.Bridge45
#check Local_spine.Chain.conditional_A1
#check Local_spine.Chain.conditional_A2
#check Local_spine.Chain.conditional_A3
#check Local_spine.Chain.conditional_A4
#check Local_spine.Chain.conditional_A5
#check Local_spine.Chain.conditional_RH

example (C : Local_spine.Chain)
    (h01 : C.Bridge01) (h12 : C.Bridge12)
    (h23 : C.Bridge23) (h34 : C.Bridge34)
    (h45 : C.Bridge45) : C.A0 → _root_.RiemannHypothesis :=
  Local_spine.conditional_local_spine_closure C h01 h12 h23 h34 h45

#print axioms Local_spine.conditional_local_spine_closure
