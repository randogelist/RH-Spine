import Spine.NoAdmission.Native.PublishedRightHalfPlaneZeroFree

/-!
# Native cutout A3: published right-half-plane zero-freeness

Minimal audit root for the third premise-free native node.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.no_admission_published_pnt.a3
route: LOCAL/NO_ADMISSION_PUBLISHED_PNT/A3
cutout: Cutouts/NoAdmission/PublishedRightHalfPlaneZeroFree.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.no_admission_published_pnt.a3.json
-/

set_option autoImplicit false

#check RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree
#print RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree
#print axioms RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree

example : RHNoAdmissionSpine.RightHalfPlaneZeroFreeNode :=
  RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree
