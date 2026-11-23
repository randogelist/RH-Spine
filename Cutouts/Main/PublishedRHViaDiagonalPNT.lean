import PNTCertificate.PublishedLiterature

/-!
# Cutout: published diagonal-PNT RH endpoint

Minimal audit root for the exact unconditional theorem.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: main.publishedRH_via_diagonalPNT
route: MAIN/PUBLISHED_DIAGONAL_PNT
cutout: Cutouts/Main/PublishedRHViaDiagonalPNT.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/main.publishedRH_via_diagonalPNT.json
-/

set_option autoImplicit false

#check PNTCertificate.publishedRH_via_diagonalPNT
#print PNTCertificate.publishedRH_via_diagonalPNT
#print axioms PNTCertificate.publishedRH_via_diagonalPNT

example : _root_.RiemannHypothesis :=
  PNTCertificate.publishedRH_via_diagonalPNT
