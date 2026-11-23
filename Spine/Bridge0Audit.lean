import Spine.Bridge0

/-!
# Bridge 0 exact endpoint and axiom audit
-/

#check RHSpine.Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows
#print RHSpine.Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows
#print axioms RHSpine.Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows

example :
    RHSpine.AdmissionAnchor →
      RHSpine.CofinalCriticalRieszWindows :=
  RHSpine.Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows
