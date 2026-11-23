import Spine.Nodes
import Mathlib.Tactic

/-!
# Bridge 2: all-theta zeta zero-free -> right-half-plane zeta zero-free

Exact bridge signature:
  AllThetaZetaZeroFree -> RightHalfPlaneZeroFree

No certificate premise, no published Landau premise, and no additional
mathematical hypothesis is exposed by this theorem.
-/

set_option autoImplicit false

namespace RHSpine

theorem allThetaZetaZeroFree_to_rightHalfPlaneZeroFree :
    AllThetaZetaZeroFree → RightHalfPlaneZeroFree := by
  intro hAll s hs hne
  by_cases hlt : s.re < 1
  · let θ : ℝ := (((1 : ℝ) / 2) + s.re) / 2
    have hhalf : (1 : ℝ) / 2 < θ := by
      dsimp [θ]
      linarith
    have hone : θ < 1 := by
      dsimp [θ]
      linarith
    have hsθ : θ < s.re := by
      dsimp [θ]
      linarith
    exact hAll θ hhalf hone s hsθ hne
  · have hsge : 1 ≤ s.re := le_of_not_gt hlt
    have hhalf : (1 : ℝ) / 2 < (3 : ℝ) / 4 := by
      norm_num
    have hone : (3 : ℝ) / 4 < 1 := by
      norm_num
    have hsθ : (3 : ℝ) / 4 < s.re := by
      linarith
    exact hAll ((3 : ℝ) / 4) hhalf hone s hsθ hne

end RHSpine
