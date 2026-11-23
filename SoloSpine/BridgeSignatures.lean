import SoloSpine.Nodes

/-!
# Exact SOLOBOLO residual-spine bridge signatures

No extra unresolved mathematical premise may be hidden in a bridge.
-/

namespace SoloSpine

abbrev B0_FiniteGenerator_to_ResidualSuccessor : Prop :=
  FiniteGeneratorAvailable → ResidualSuccessorExists

abbrev B1_ResidualSuccessor_to_Envelope : Prop :=
  ResidualSuccessorExists → ResidualEnvelopeExists

abbrev B2_Envelope_to_UniformResidual : Prop :=
  ResidualEnvelopeExists → UniformResidualExists

abbrev B3_UniformResidual_to_ThetaSlitNonvanishing : Prop :=
  UniformResidualExists → ThetaSlitNonvanishing

abbrev B4_ThetaSlitNonvanishing_to_RightHalfPlaneZeroFree : Prop :=
  ThetaSlitNonvanishing → RightHalfPlaneZeroFree

abbrev B5_RightHalfPlaneZeroFree_to_RH : Prop :=
  RightHalfPlaneZeroFree → _root_.RiemannHypothesis

end SoloSpine
