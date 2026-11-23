import Spine.Nodes

/-!
# Active sealed top-level contract

The proof of this contract is frozen on seal/RH-SPINE_SEALED.
Main intentionally exposes only the contract and the Admission Anchor.
-/

namespace RHSpine

abbrev SealedTopLevelContract : Prop :=
  AdmissionAnchor → _root_.RiemannHypothesis

end RHSpine
