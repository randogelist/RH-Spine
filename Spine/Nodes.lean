import Formalism.StatementOC

/-!
# Active RH-Spine node

After the final seal, only the Admission Anchor remains an active top-level
semantic node. The internal sealed nodes are archived on
archive/expanded-spine-sealed-v1.
-/

set_option autoImplicit false
noncomputable section

open Complex Set

namespace RHSpine

def stageQ (shift stage : ℕ) : ℕ :=
  shift + stage + 1

def IntegerWindow (M : ℕ) (y : ℝ) : Prop :=
  (M : ℝ) ≤ y ∧ y ^ 3 ≤ (M : ℝ) ^ 4

/-- Sole active entry point for witness admission. -/
def AdmissionAnchor : Prop :=
  ∃ shift : ℕ, ∃ start : ℕ → ℕ,
    ∀ stage : ℕ,
      max (stage + 1) 5 ≤ start stage ∧
      ∀ y : ℝ,
        IntegerWindow (start stage) y →
        Formalism.Gz y ^ (2 * stageQ shift stage + 1) ≤
          y ^ (stageQ shift stage + 1)

abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

end RHSpine
