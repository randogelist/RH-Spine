import Spine.MainSpine
import PNTCertificate.DiagonalWindows

/-!
# Integrated structural Spine seal candidate

Canonical route:
  S0 -> S1 -> S2 -> AdmissionAnchor -> RiemannHypothesis

This module closes the preserved AdmissionAnchor socket in the current source
graph by converting it back to the equivalent DiagonalIntegerWindows statement
and invoking the PNT endpoint. It then composes all four exact bridges and
constructs the published structural entry.

Prepared source only until matching external compile/exact-type/axiom audit.
-/

set_option autoImplicit false
noncomputable section

namespace RHSpine.Structural

/-- Reverse semantic adapter from the preserved AdmissionAnchor socket back to
the PNT diagonal stream. -/
theorem admissionAnchor_to_s2 :
    RHSpine.AdmissionAnchor → S2 := by
  rintro ⟨shift, start, hstage⟩
  refine ⟨shift, start, ?_⟩
  intro stage
  obtain ⟨hstart, hbound⟩ := hstage stage
  refine ⟨hstart, ?_⟩
  intro y hy
  have hy' : RHSpine.IntegerWindow (start stage) y := by
    simpa [PNTCertificate.IntegerWindow, RHSpine.IntegerWindow] using hy
  have hb := hbound y hy'
  simpa [PNTCertificate.stageQ, RHSpine.stageQ] using hb

/-- Current-source implementation of the fourth exact bridge A0 -> RH. -/
theorem admissionAnchor_to_rh :
    RHSpine.AdmissionAnchor → _root_.RiemannHypothesis := by
  intro h
  exact PNTCertificate.nativeRH_of_diagonalIntegerWindows
    (admissionAnchor_to_s2 h)

end RHSpine.Structural

namespace RHSpine.MainSpine

/-- Exact integrated structural Spine from S0 to literal Mathlib RH. -/
theorem structural_spine_to_rh :
    S0 → Root :=
  conditional_spine_closure
    RHSpine.Structural.s0_to_s1
    RHSpine.Structural.s1_to_s2
    RHSpine.Structural.s2_to_admissionAnchor
    RHSpine.Structural.admissionAnchor_to_rh

/-- Unconditional structural-source root candidate. -/
theorem published_structural_rh :
    _root_.RiemannHypothesis :=
  structural_spine_to_rh RHSpine.Structural.published_s0

end RHSpine.MainSpine
