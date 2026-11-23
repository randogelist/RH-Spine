import Spine.Bridge1

/-!
# Bridge 1 exact endpoint and axiom audit
-/

#check RHSpine.Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree
#print RHSpine.Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree
#print axioms RHSpine.Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree

example :
    RHSpine.CofinalCriticalRieszWindows →
      RHSpine.AllThetaZetaZeroFree :=
  RHSpine.Bridge1.cofinalCriticalRieszWindows_to_allThetaZetaZeroFree
