import Spine.MainSpine

#check RHSpine.Structural.S0
#check RHSpine.Structural.S1
#check RHSpine.Structural.S2
#check RHSpine.AdmissionAnchor
#check RHSpine.TerminalRH

#check RHSpine.Structural.s0_to_s1
#check RHSpine.Structural.s1_to_s2
#check RHSpine.Structural.s2_to_admissionAnchor
#check RHSpine.Structural.structural_prefix_to_admissionAnchor
#check RHSpine.Structural.published_s0
#check RHSpine.Structural.published_admissionAnchor

#check RHSpine.MainSpine.conditional_spine_closure
#check RHSpine.MainSpine.structural_prefix_to_anchor
#check RHSpine.MainSpine.structural_entry_to_rh

#print axioms RHSpine.Structural.s0_to_s1
#print axioms RHSpine.Structural.s1_to_s2
#print axioms RHSpine.Structural.s2_to_admissionAnchor
#print axioms RHSpine.Structural.structural_prefix_to_admissionAnchor
#print axioms RHSpine.Structural.published_admissionAnchor
#print axioms RHSpine.MainSpine.conditional_spine_closure

example :
    RHSpine.MainSpine.S0 → RHSpine.AdmissionAnchor :=
  RHSpine.MainSpine.structural_prefix_to_anchor

example
    (hARH : RHSpine.AdmissionAnchor → _root_.RiemannHypothesis) :
    RHSpine.MainSpine.S0 → _root_.RiemannHypothesis :=
  RHSpine.MainSpine.structural_entry_to_rh hARH
