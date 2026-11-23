import Spine.StructuralConditionalClosure

#check RHSpine.Structural.S0
#check RHSpine.Structural.S1
#check RHSpine.Structural.S2

#check RHSpine.Structural.conditional_anchor_closure
#check RHSpine.Structural.conditional_rh_closure

example
    (h01 : RHSpine.Structural.S0 → RHSpine.Structural.S1)
    (h12 : RHSpine.Structural.S1 → RHSpine.Structural.S2)
    (h2A : RHSpine.Structural.S2 → RHSpine.AdmissionAnchor) :
    RHSpine.Structural.S0 → RHSpine.AdmissionAnchor :=
  RHSpine.Structural.conditional_anchor_closure h01 h12 h2A

example
    (h01 : RHSpine.Structural.S0 → RHSpine.Structural.S1)
    (h12 : RHSpine.Structural.S1 → RHSpine.Structural.S2)
    (h2A : RHSpine.Structural.S2 → RHSpine.AdmissionAnchor)
    (hARH : RHSpine.SealedTopLevelContract) :
    RHSpine.Structural.S0 → _root_.RiemannHypothesis :=
  RHSpine.Structural.conditional_rh_closure h01 h12 h2A hARH
