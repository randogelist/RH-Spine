import SoloSpine.ConditionalEndpoints

/-!
# Canonical conditional SOLOBOLO residual-spine harness
-/

namespace SoloSpine

/-- Exact conditional closure of the B-tier spine A0 -> ... -> A5. -/
theorem conditional_solobolo_spine_closure
    (h01 : B0_ResidualSuccessor_to_Envelope)
    (h12 : B1_Envelope_to_UniformResidual)
    (h23 : B2_UniformResidual_to_ThetaSlitNonvanishing)
    (h34 : B3_ThetaSlitNonvanishing_to_RightHalfPlaneZeroFree)
    (h45 : B4_RightHalfPlaneZeroFree_to_RH) :
    SOLOBOLOResidualSuccessor → _root_.RiemannHypothesis :=
  conditional_rh_of_residualSuccessor h01 h12 h23 h34 h45

end SoloSpine
