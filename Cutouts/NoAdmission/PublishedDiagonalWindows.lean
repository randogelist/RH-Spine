import Spine.NoAdmission.Native.PublishedDiagonalWindows

/-!
# Native cutout A2: published diagonal integer windows

Minimal audit root for the second premise-free native node.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.no_admission_published_pnt.a2
route: LOCAL/NO_ADMISSION_PUBLISHED_PNT/A2
cutout: Cutouts/NoAdmission/PublishedDiagonalWindows.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.no_admission_published_pnt.a2.json
-/

set_option autoImplicit false

#check RHNoAdmissionSpine.publishedDiagonalWindows
#print RHNoAdmissionSpine.publishedDiagonalWindows
#print axioms RHNoAdmissionSpine.publishedDiagonalWindows

example : RHNoAdmissionSpine.DiagonalWindowsNode :=
  RHNoAdmissionSpine.publishedDiagonalWindows
