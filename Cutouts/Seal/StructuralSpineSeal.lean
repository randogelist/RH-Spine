import Spine.StructuralSeal

/-!
# Seal cutout: structural Main Spine

Audits exact bridge signatures and the unconditional integrated endpoint.
-/

set_option autoImplicit false

#check RHSpine.Structural.s0_to_s1
#check RHSpine.Structural.s1_to_s2
#check RHSpine.Structural.s2_to_admissionAnchor
#check RHSpine.Structural.admissionAnchor_to_rh
#check RHSpine.MainSpine.structural_spine_to_rh
#check RHSpine.Structural.published_s0
#check RHSpine.MainSpine.published_structural_rh

#print RHSpine.Structural.s0_to_s1
#print RHSpine.Structural.s1_to_s2
#print RHSpine.Structural.s2_to_admissionAnchor
#print RHSpine.Structural.admissionAnchor_to_rh
#print RHSpine.MainSpine.structural_spine_to_rh
#print RHSpine.MainSpine.published_structural_rh

#print axioms RHSpine.Structural.s0_to_s1
#print axioms RHSpine.Structural.s1_to_s2
#print axioms RHSpine.Structural.s2_to_admissionAnchor
#print axioms RHSpine.Structural.admissionAnchor_to_rh
#print axioms RHSpine.MainSpine.structural_spine_to_rh
#print axioms RHSpine.Structural.published_s0
#print axioms RHSpine.MainSpine.published_structural_rh

example :
    RHSpine.MainSpine.S0 → _root_.RiemannHypothesis :=
  RHSpine.MainSpine.structural_spine_to_rh

example : _root_.RiemannHypothesis :=
  RHSpine.MainSpine.published_structural_rh
