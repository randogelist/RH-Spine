import Spine.NoAdmission.Native.PublishedRightHalfPlaneZeroFree

/-!
# Native A4: literal Mathlib Riemann Hypothesis

This is the terminal premise-free native node.  It is built from the preceding
native A3 theorem and the exact A3→RH Bridge; no precomposed PNTCertificate RH
shortcut is used.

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

/-- Literal Mathlib RH obtained by the premise-free native prefix. -/
theorem nativeRH : TerminalRH :=
  bridge_rightHalfPlaneZeroFree_to_nativeRH publishedRightHalfPlaneZeroFree

end RHNoAdmissionSpine
