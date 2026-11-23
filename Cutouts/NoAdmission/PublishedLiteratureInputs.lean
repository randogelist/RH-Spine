import Spine.NoAdmission.Seed

/-!
# Native cutout A0: published literature inputs

Minimal audit root for the premise-free source seed.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.no_admission_published_pnt.a0
route: LOCAL/NO_ADMISSION_PUBLISHED_PNT/A0
cutout: Cutouts/NoAdmission/PublishedLiteratureInputs.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.no_admission_published_pnt.a0.json
-/

set_option autoImplicit false

#check RHNoAdmissionSpine.publishedLiteratureInputs
#print RHNoAdmissionSpine.publishedLiteratureInputs
#print axioms RHNoAdmissionSpine.publishedLiteratureInputs

example : RHNoAdmissionSpine.PublishedLiteratureInputs :=
  RHNoAdmissionSpine.publishedLiteratureInputs
