import Spine.Bridge0
import Downstream.Closure

/-!
# Final RH-Spine seal

Composition of the exact frozen B0 theorem with the externally audited
frozen downstream A1 -> RH theorem.
-/

set_option autoImplicit false

namespace RHSpine

theorem rh_of_admission_anchor :
    AdmissionAnchor → _root_.RiemannHypothesis := by
  intro h
  exact cofinalCriticalRieszWindows_to_rh
    (Bridge0.admissionAnchor_to_cofinalCriticalRieszWindows h)

end RHSpine
