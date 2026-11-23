import Spine.NoAdmission.Native.NativeRH

/-!
# Native cutout A4: no-admission published-PNT RH endpoint

Minimal audit root for the terminal premise-free native theorem.  Earlier
native nodes have their own cutouts and are compiled first by CI.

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

#check RHNoAdmissionSpine.nativeRH
#print RHNoAdmissionSpine.nativeRH
#print axioms RHNoAdmissionSpine.nativeRH

example : _root_.RiemannHypothesis :=
  RHNoAdmissionSpine.nativeRH
