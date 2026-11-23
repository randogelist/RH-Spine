import Spine.StructuralConditionalClosure

/-!
# Structural Spine bridges

Prepared direct implementations of the three new witness-free prefix bridges:

  SB0 : S0 -> S1
  SB1 : S1 -> S2
  SB2 : S2 -> AdmissionAnchor

These are source-level candidates until matching external compilation,
exact-type, and transitive-axiom audits pass.
-/

set_option autoImplicit false
noncomputable section

namespace RHSpine.Structural

/-- SB0: the published literature bundle together with VWin supplies the
zeta-specialized quantitative window gain. -/
theorem s0_to_s1 :
    S0 → S1 := by
  rintro ⟨⟨O⟩, hV⟩
  exact PNTCertificate.zetaWindowGain_of_literature_of_vWin O hV

/-- SB1: quantitative zeta windows yield the diagonal integer-window stream. -/
theorem s1_to_s2 :
    S1 → S2 :=
  PNTCertificate.diagonalIntegerWindows_of_zetaWindowGain

/-- SB2: the diagonal integer-window stream is semantically the preserved
RH-Spine AdmissionAnchor socket. -/
theorem s2_to_admissionAnchor :
    S2 → RHSpine.AdmissionAnchor := by
  rintro ⟨shift, start, hstage⟩
  refine ⟨shift, start, ?_⟩
  intro stage
  obtain ⟨hstart, hbound⟩ := hstage stage
  refine ⟨hstart, ?_⟩
  intro y hy
  have hy' : PNTCertificate.IntegerWindow (start stage) y := by
    simpa [PNTCertificate.IntegerWindow, RHSpine.IntegerWindow] using hy
  have hb := hbound y hy'
  simpa [PNTCertificate.stageQ, RHSpine.stageQ] using hb

/-- Prepared direct composition of the structural prefix into the sealed socket. -/
theorem structural_prefix_to_admissionAnchor :
    S0 → RHSpine.AdmissionAnchor :=
  conditional_anchor_closure s0_to_s1 s1_to_s2 s2_to_admissionAnchor

/-- Canonical source inhabitant of S0 from the published row/local-Langlands
construction. -/
theorem published_s0 : S0 := by
  let hrow :=
    UpperTheory.Gal.Int.galoisLocalGlobalStrong_recParameter
  let O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements :=
    ⟨hrow, UpperTheory.Zero.LLC.recTExists, hrow⟩
  exact ⟨⟨O⟩, UpperTheory.One.vwin_of_row hrow⟩

/-- Prepared source-level construction of the preserved AdmissionAnchor via the
new structural prefix. -/
theorem published_admissionAnchor :
    RHSpine.AdmissionAnchor :=
  structural_prefix_to_admissionAnchor published_s0

end RHSpine.Structural
