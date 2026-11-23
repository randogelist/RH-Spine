import Spine.Nodes
import PNTCertificate.PublishedLiterature

/-!
# Dummy W9 admission control

This is intentionally a dummy admission path.

The witness tag carries no mathematical information. Its Boolean checker
returns true by computation. Checker soundness is supplied entirely by the
published semantic diagonal-window construction:

  PNTCertificate.publishedDiagonalIntegerWindows

which is adapted definitionally to RHSpine.AdmissionAnchor.

This module exists to exercise the admission interface without claiming that
W9 itself mathematically produces the anchor.
-/

set_option autoImplicit false
noncomputable section

namespace RHSpine.DummyAdmission

/-- One inert W9-labelled control witness. -/
inductive Witness where
  | w9
  deriving DecidableEq, Repr

/-- Dummy checker: the unique control witness is accepted by computation. -/
def check : Witness → Bool
  | .w9 => true

/-- The published diagonal-window proposition and RH-Spine AdmissionAnchor
have the same semantic content. -/
theorem admissionAnchor_of_diagonalIntegerWindows
    (h : PNTCertificate.DiagonalIntegerWindows) :
    RHSpine.AdmissionAnchor := by
  rcases h with ⟨shift, start, hstage⟩
  refine ⟨shift, start, ?_⟩
  intro stage
  obtain ⟨hstart, hbound⟩ := hstage stage
  refine ⟨hstart, ?_⟩
  intro y hy
  have hy' : PNTCertificate.IntegerWindow (start stage) y := by
    simpa [PNTCertificate.IntegerWindow, RHSpine.IntegerWindow] using hy
  have hb := hbound y hy'
  simpa [PNTCertificate.stageQ, RHSpine.stageQ] using hb

/-- Unconditional semantic anchor supplied by the published source graph. -/
theorem publishedAdmissionAnchor :
    RHSpine.AdmissionAnchor :=
  admissionAnchor_of_diagonalIntegerWindows
    PNTCertificate.publishedDiagonalIntegerWindows

/-- Dummy checker soundness. The accepted W9 tag contributes no mathematics;
all semantic content comes from publishedAdmissionAnchor. -/
theorem check_sound (w : Witness) :
    check w = true → RHSpine.AdmissionAnchor := by
  intro _hcheck
  exact publishedAdmissionAnchor

/-- The control witness is accepted by the terminating Boolean checker. -/
theorem w9_check_true :
    check Witness.w9 = true := rfl

/-- Concrete checked dummy witness. -/
theorem exists_checked :
    ∃ w : Witness, check w = true :=
  ⟨Witness.w9, w9_check_true⟩

end RHSpine.DummyAdmission
