import Spine.NoAdmission.Nodes

/-!
# Unconditional source seed for the no-admission spine

The seed is the same published row/local-Langlands/VWin package used upstream
of `PNTCertificate.publishedZetaWindowGain`. It is source data, not an admitted
finite witness.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- Premise-free construction of the published literature input node. -/
theorem publishedLiteratureInputs : PublishedLiteratureInputs := by
  let hrow :=
    UpperTheory.Gal.Int.galoisLocalGlobalStrong_recParameter
  let O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements :=
    ⟨hrow, UpperTheory.Zero.LLC.recTExists, hrow⟩
  exact ⟨O, UpperTheory.One.vwin_of_row hrow⟩

end RHNoAdmissionSpine
