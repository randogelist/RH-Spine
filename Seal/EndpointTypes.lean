import Seal.Closure

#check RHSpine.Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows
#check RHSpine.cofinalCriticalRieszWindows_to_rh
#check RHSpine.rh_of_admission_anchor

#print RHSpine.rh_of_admission_anchor
#print axioms RHSpine.rh_of_admission_anchor

example :
    RHSpine.AdmissionAnchor → _root_.RiemannHypothesis :=
  RHSpine.rh_of_admission_anchor
