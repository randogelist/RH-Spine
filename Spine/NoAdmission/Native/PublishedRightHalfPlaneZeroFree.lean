import Spine.NoAdmission.Native.PublishedDiagonalWindows

/-!
# Native A3: published right-half-plane zero-freeness

This module extends the premise-free native prefix only through the A2→A3
Bridge.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Premise-free right-half-plane nonvanishing node. -/
theorem publishedRightHalfPlaneZeroFree : RightHalfPlaneZeroFreeNode :=
  bridge_diagonalWindows_to_rightHalfPlaneZeroFree publishedDiagonalWindows

end RHNoAdmissionSpine
