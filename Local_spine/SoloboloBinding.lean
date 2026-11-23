import Local_spine.Core
import SoloSpine.Nodes

/-!
# SOLOBOLO semantic binding for the local chain kernel

This file binds the generic Local_spine nodes to the exact SOLOBOLO B-tier
semantic propositions. It is deliberately separate from the local composition
kernel so the latter can be certified independently.
-/

set_option autoImplicit false
noncomputable section

namespace Local_spine

def solobolo : Chain where
  A0 := SoloSpine.SOLOBOLOResidualSuccessor
  A1 := SoloSpine.SOLOBOLOResidualEnvelope
  A2 := SoloSpine.SOLOBOLOUniformResidual
  A3 := SoloSpine.ThetaSlitNonvanishing
  A4 := SoloSpine.RightHalfPlaneZeroFree

end Local_spine
