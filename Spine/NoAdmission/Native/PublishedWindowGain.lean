import Spine.NoAdmission.Seed
import Spine.NoAdmission.Bridges

/-!
# Native A1: published zeta-window gain

This is the first premise-free native node after the published source seed.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Premise-free published zeta-window node. -/
theorem publishedWindowGain : WindowGainNode :=
  bridge_publishedInputs_to_windowGain publishedLiteratureInputs

end RHNoAdmissionSpine
