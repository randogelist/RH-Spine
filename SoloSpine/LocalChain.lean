import SoloSpine.Nodes

/-!
# Local SOLOBOLO chain spine

This file is the canonical local chain interface.  It owns its A0...A5 names
and bridge signatures.  No node or bridge from the sealed RH-Spine is imported
as part of the chain definition.

The last node is literally Mathlib's `_root_.RiemannHypothesis`.
-/

set_option autoImplicit false
noncomputable section

namespace SoloSpine.LocalChain

abbrev A0 : Prop := SoloSpine.SOLOBOLOResidualSuccessor
abbrev A1 : Prop := SoloSpine.SOLOBOLOResidualEnvelope
abbrev A2 : Prop := SoloSpine.SOLOBOLOUniformResidual
abbrev A3 : Prop := SoloSpine.ThetaSlitNonvanishing
abbrev A4 : Prop := SoloSpine.RightHalfPlaneZeroFree
abbrev A5 : Prop := _root_.RiemannHypothesis

abbrev Bridge01 : Prop := A0 → A1
abbrev Bridge12 : Prop := A1 → A2
abbrev Bridge23 : Prop := A2 → A3
abbrev Bridge34 : Prop := A3 → A4
abbrev Bridge45 : Prop := A4 → A5

end SoloSpine.LocalChain
