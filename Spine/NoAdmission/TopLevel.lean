import Spine.NoAdmission.Seed
import Spine.NoAdmission.Bridges
import Spine.NoAdmission.ConditionalEndpoints

/-!
# Integrated no-admission published-PNT spine

The concrete composition is obtained by instantiating the generic conditional
endpoint harness with the four explicit bridge theorems. The existing
precomposed `PNTCertificate.publishedRH_via_diagonalPNT` theorem is not used.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.no_admission_published_pnt.nativeRH
route: LOCAL/NO_ADMISSION_PUBLISHED_PNT
cutout: Cutouts/NoAdmission/NativeRH.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.no_admission_published_pnt.nativeRH.json
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Concrete conditional closure obtained only from the four bridge endpoints. -/
theorem conditional_spine_closure : NoAdmissionSpineContract :=
  conditional_endpoints_compose
    bridge_publishedInputs_to_windowGain
    bridge_windowGain_to_diagonalWindows
    bridge_diagonalWindows_to_rightHalfPlaneZeroFree
    bridge_rightHalfPlaneZeroFree_to_nativeRH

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
  conditional_spine_closure publishedLiteratureInputs

end RHNoAdmissionSpine
