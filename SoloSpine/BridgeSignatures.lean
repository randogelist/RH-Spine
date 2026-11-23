import SoloSpine.Nodes

/-!
# Exact SOLOBOLO residual-spine bridge signatures

Each bridge has exactly one source node and one destination node.
No additional unresolved mathematical premise is hidden in a signature.
-/

namespace SoloSpine

abbrev B0_ResidualSuccessor_to_Envelope : Prop :=
  SOLOBOLOResidualSuccessor → SOLOBOLOResidualEnvelope

abbrev B1_Envelope_to_UniformResidual : Prop :=
  SOLOBOLOResidualEnvelope → SOLOBOLOUniformResidual

abbrev B2_UniformResidual_to_ThetaSlitNonvanishing : Prop :=
  SOLOBOLOUniformResidual → ThetaSlitNonvanishing

abbrev B3_ThetaSlitNonvanishing_to_RightHalfPlaneZeroFree : Prop :=
  ThetaSlitNonvanishing → RightHalfPlaneZeroFree

abbrev B4_RightHalfPlaneZeroFree_to_RH : Prop :=
  RightHalfPlaneZeroFree → _root_.RiemannHypothesis

end SoloSpine
