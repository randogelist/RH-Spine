import Spine.Nodes

/-!
# Preserved sealed suffix contract

The proof of this suffix contract is frozen on seal/RH-SPINE_SEALED.
The active Main Spine now places the structural S0 -> S1 -> S2 prefix in front
of this preserved AdmissionAnchor -> RH socket.
-/

namespace RHSpine

abbrev SealedTopLevelContract : Prop :=
  AdmissionAnchor → _root_.RiemannHypothesis

end RHSpine
