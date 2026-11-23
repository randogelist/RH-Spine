import Spine.NoAdmission.Seed
import Spine.NoAdmission.Bridges

/-!
# Integrated no-admission published-PNT spine

The composition is written only from the four explicit bridge theorems. The
existing precomposed `PNTCertificate.publishedRH_via_diagonalPNT` theorem is not
used here.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Conditional closure of the newly defined four-bridge spine. -/
theorem conditional_spine_closure : NoAdmissionSpineContract := by
  intro hInputs
  exact bridge_rightHalfPlaneZeroFree_to_nativeRH
    (bridge_diagonalWindows_to_rightHalfPlaneZeroFree
      (bridge_windowGain_to_diagonalWindows
        (bridge_publishedInputs_to_windowGain hInputs)))

/-- Premise-free published zeta-window node. -/
theorem publishedWindowGain : WindowGainNode :=
  bridge_publishedInputs_to_windowGain publishedLiteratureInputs

/-- Premise-free semantic diagonal-window node. -/
theorem publishedDiagonalWindows : DiagonalWindowsNode :=
  bridge_windowGain_to_diagonalWindows publishedWindowGain

/-- Premise-free right-half-plane nonvanishing node. -/
theorem publishedRightHalfPlaneZeroFree : RightHalfPlaneZeroFreeNode :=
  bridge_diagonalWindows_to_rightHalfPlaneZeroFree publishedDiagonalWindows

/-- Literal Mathlib RH obtained by the newly composed no-admission spine. -/
theorem nativeRH : TerminalRH :=
  bridge_rightHalfPlaneZeroFree_to_nativeRH
    publishedRightHalfPlaneZeroFree

end RHNoAdmissionSpine
