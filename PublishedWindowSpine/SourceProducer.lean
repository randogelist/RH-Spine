import PublishedWindowSpine.Nodes

/-!
# Unconditional published source producer

This module constructs the entry node P₀ from the exact row, local-Langlands,
and VWin theorems used by the pinned published source graph.
-/

set_option autoImplicit false
noncomputable section

namespace PublishedWindowSpine

/-- Unconditional producer for P₀. This is a semantic source theorem, not a
finite witness or Boolean admission checker. -/
theorem publishedSourceBundle : SourceBundle := by
  let hrow :=
    UpperTheory.Gal.Int.galoisLocalGlobalStrong_recParameter
  let O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements :=
    ⟨hrow, UpperTheory.Zero.LLC.recTExists, hrow⟩
  exact ⟨O, UpperTheory.One.vwin_of_row hrow⟩

end PublishedWindowSpine
