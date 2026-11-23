import Spine.NoAdmission.Native.PublishedWindowGain

/-!
# Native A2: published diagonal integer-window stream

This module extends the premise-free native prefix only through the A1→A2
Bridge.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Premise-free semantic diagonal-window node. -/
theorem publishedDiagonalWindows : DiagonalWindowsNode :=
  bridge_windowGain_to_diagonalWindows publishedWindowGain

end RHNoAdmissionSpine
