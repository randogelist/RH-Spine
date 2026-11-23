import PublishedWindowSpine.ConditionalClosure

/-!
# Cutout: published-window conditional local spine

Minimal audit root for the exact conditional composition endpoint.

STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: local.published-window-direct.conditional
route: LOCAL/PUBLISHED_WINDOW_DIRECT/P0_TO_RH_CONDITIONAL
cutout: Cutouts/Local/PublishedWindowConditionalClosure.lean
upstream_lines: AUTO
downstream_lines: AUTO
metric_evidence: UNMEASURED
measured_revision: UNMEASURED
measured_run: UNMEASURED
route_manifest: metrics/routes/local.published-window-direct.conditional.json
-/

set_option autoImplicit false

open PublishedWindowSpine

#check PublishedWindowSpine.conditional_spine_closure
#print PublishedWindowSpine.conditional_spine_closure
#print axioms PublishedWindowSpine.conditional_spine_closure

example :
    (PublishedWindowSpine.SourceBundle → PublishedWindowSpine.ZetaWindowGain) →
    (PublishedWindowSpine.ZetaWindowGain →
      PublishedWindowSpine.RightHalfPlaneZeroFree) →
    (PublishedWindowSpine.RightHalfPlaneZeroFree →
      _root_.RiemannHypothesis) →
    PublishedWindowSpine.SourceBundle →
    _root_.RiemannHypothesis :=
  PublishedWindowSpine.conditional_spine_closure
