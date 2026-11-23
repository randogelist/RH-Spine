import Spine.NoAdmission.Bridges
import Spine.NoAdmission.ConditionalEndpoints

/-!
# Conditional no-admission spine composition

This module composes only the four exact Bridge signatures.  It does not
construct the premise-free published seed or any premise-free native node.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Concrete conditional closure obtained only from the four Bridge endpoints. -/
theorem conditional_spine_closure : NoAdmissionSpineContract :=
  conditional_endpoints_compose
    bridge_publishedInputs_to_windowGain
    bridge_windowGain_to_diagonalWindows
    bridge_diagonalWindows_to_rightHalfPlaneZeroFree
    bridge_rightHalfPlaneZeroFree_to_nativeRH

end RHNoAdmissionSpine
