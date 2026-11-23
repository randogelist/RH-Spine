import SoloSpine.Nodes

/-!
# Local SOLOBOLO chain nodes

This library is a thin local-chain surface over the semantic SOLOBOLO nodes.
It does not import or depend on the sealed RH-Spine chain.
-/

set_option autoImplicit false
noncomputable section

namespace Local_spine

abbrev A0 : Prop := SoloSpine.SOLOBOLOResidualSuccessor
abbrev A1 : Prop := SoloSpine.SOLOBOLOResidualEnvelope
abbrev A2 : Prop := SoloSpine.SOLOBOLOUniformResidual
abbrev A3 : Prop := SoloSpine.ThetaSlitNonvanishing
abbrev A4 : Prop := SoloSpine.RightHalfPlaneZeroFree
abbrev A5 : Prop := _root_.RiemannHypothesis

end Local_spine
