import Spine.NoAdmission.Native.PublishedWindowGain

/-!
# Native cutout A1: published zeta-window gain

Minimal audit root for the first premise-free native node.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.no_admission_published_pnt.a1
route: LOCAL/NO_ADMISSION_PUBLISHED_PNT/A1
cutout: Cutouts/NoAdmission/PublishedWindowGain.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.no_admission_published_pnt.a1.json
-/

set_option autoImplicit false

#check RHNoAdmissionSpine.publishedWindowGain
#print RHNoAdmissionSpine.publishedWindowGain
#print axioms RHNoAdmissionSpine.publishedWindowGain

example : RHNoAdmissionSpine.WindowGainNode :=
  RHNoAdmissionSpine.publishedWindowGain
