import PNTCertificate.PublishedCut
import PNTCertificate.DiagonalWindows

/-!
# Noncomputable extraction of the diagonal arithmetic stream

SOURCE_ONLY candidate. No local Lean, Lake, kernel, or checker execution was
used while preparing this file.

This module validates the chosen arithmetic cut at the semantic level:
`ZetaWindowGain` supplies cofinal `Formalism.Gz` windows, and classical choice
selects one real window per stage. Rounding its start upward yields the natural
cubic/quartic subwindow used by `DiagonalIntegerWindows`.

The extraction is intentionally noncomputable. It does not solve finite
Skolemization or checker soundness.
-/

set_option autoImplicit false
noncomputable section

open Set
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain

namespace PNTCertificate

/-- The published zeta window gain supplies a `3/2`-window for every odd
critical exponent. -/
theorem hasWindows_gz_oddExponent_of_zetaWindowGain
    (hgain : ZetaWindowGain) (q : ℕ) :
    HasWindows {x : ℝ | Formalism.Gz x ≤ x ^ oddExponent q} ((3 : ℝ) / 2) := by
  obtain ⟨eD, eL, ε₁, hε₁, hfamilies⟩ := hgain
  let C : ℝ := eD + eL + 7
  let gap : ℝ := oddExponent q - (1 : ℝ) / 2
  have hgap : 0 < gap := by
    dsimp [gap]
    rw [oddExponent_eq_half_add]
    positivity
  let ε : ℝ := min (ε₁ / 2) (gap / (2 * (|C| + 1)))
  have hε0 : 0 < ε := by
    dsimp [ε]
    exact lt_min (half_pos hε₁) (div_pos hgap (by positivity))
  have hεlt : ε < ε₁ := by
    have hle : ε ≤ ε₁ / 2 := by
      dsimp [ε]
      exact min_le_left _ _
    linarith
  have hεbound : ε ≤ gap / (2 * (|C| + 1)) := by
    dsimp [ε]
    exact min_le_right _ _
  have hden : 0 < 2 * (|C| + 1) := by positivity
  have hscaled : ε * (2 * (|C| + 1)) ≤ gap :=
    (le_div_iff₀ hden).mp hεbound
  have hCε : C * ε ≤ gap := by
    have h1 : C * ε ≤ |C| * ε :=
      mul_le_mul_of_nonneg_right (le_abs_self C) hε0.le
    have h2 : |C| * ε ≤ (|C| + 1) * ε := by
      apply mul_le_mul_of_nonneg_right
      · linarith [abs_nonneg C]
      · exact hε0.le
    have h3 : (|C| + 1) * ε ≤ ε * (2 * (|C| + 1)) := by
      have hnonneg : 0 ≤ (|C| + 1) * ε :=
        mul_nonneg (by positivity) hε0.le
      nlinarith
    exact h1.trans (h2.trans (h3.trans hscaled))
  have hexponent :
      (1 : ℝ) / 2 + (eD + eL + 7) * ε ≤ oddExponent q := by
    dsimp [C, gap] at hCε
    linarith
  obtain ⟨Fm, hEFam, hWindows, hTied⟩ :=
    hfamilies ε hε0 hεlt
  obtain ⟨x₁, hx₁⟩ :=
    UpperTheory.Comparison₂.level_gm_le_on_family_scales
      (Level.cyc PChar.one) eD eL ε hε0 Fm hEFam hTied
  have hw : HasWindows Fm.toFamCore.Win ((3 : ℝ) / 2) :=
    (windows_iff Fm.toFamCore ((3 : ℝ) / 2)).1 hWindows
  apply hw.mono (x0 := max x₁ 1)
  intro x hx hxWin
  have hxThreshold : x₁ ≤ x :=
    (le_max_left x₁ 1).trans hx
  have hxOne : 1 ≤ x :=
    (le_max_right x₁ 1).trans hx
  have hbound := hx₁ x hxThreshold hxWin
  rw [zetaLevel_gm_eq_gz] at hbound
  exact hbound.trans
    (Real.rpow_le_rpow_of_exponent_le hxOne hexponent)

/-- Rounding a real start `Y>=5` upward gives a cubic/quartic integer subwindow
inside the original `3/2` window. -/
theorem ceil_integerWindow_mem_threeHalves
    {Y y : ℝ} (hY : 5 ≤ Y)
    (hy : IntegerWindow (Nat.ceil Y) y) :
    y ∈ Set.Icc Y (Y ^ ((3 : ℝ) / 2)) := by
  have hY0 : 0 ≤ Y := by linarith
  have hYceil : Y ≤ (Nat.ceil Y : ℝ) := Nat.le_ceil Y
  constructor
  · exact hYceil.trans hy.1
  · have hceilLt : (Nat.ceil Y : ℝ) < Y + 1 :=
      Nat.ceil_lt_add_one hY0
    have hceilSixFifths :
        (Nat.ceil Y : ℝ) ≤ ((6 : ℝ) / 5) * Y := by
      have hYplus : Y + 1 ≤ ((6 : ℝ) / 5) * Y := by
        linarith
      exact hceilLt.le.trans hYplus
    have hceil0 : (0 : ℝ) ≤ Nat.ceil Y := by positivity
    have hpow8 :
        (Nat.ceil Y : ℝ) ^ 8 ≤ (((6 : ℝ) / 5) * Y) ^ 8 :=
      pow_le_pow_left₀ hceil0 hceilSixFifths 8
    have hratio : (((6 : ℝ) / 5) ^ 8) ≤ 5 := by
      norm_num
    have hupper8 : (((6 : ℝ) / 5) * Y) ^ 8 ≤ Y ^ 9 := by
      calc
        (((6 : ℝ) / 5) * Y) ^ 8 = ((6 : ℝ) / 5) ^ 8 * Y ^ 8 := by ring
        _ ≤ 5 * Y ^ 8 :=
          mul_le_mul_of_nonneg_right hratio (pow_nonneg hY0 8)
        _ ≤ Y * Y ^ 8 :=
          mul_le_mul_of_nonneg_right hY (pow_nonneg hY0 8)
        _ = Y ^ 9 := by ring
    have hceilY : (Nat.ceil Y : ℝ) ^ 8 ≤ Y ^ 9 :=
      hpow8.trans hupper8
    have hy0 : 0 ≤ y := by
      exact hY0.trans (hYceil.trans hy.1)
    have hy6 : y ^ 6 ≤ (Nat.ceil Y : ℝ) ^ 8 := by
      calc
        y ^ 6 = (y ^ 3) ^ 2 := by ring
        _ ≤ ((Nat.ceil Y : ℝ) ^ 4) ^ 2 :=
          pow_le_pow_left₀ (pow_nonneg hy0 3) hy.2 2
        _ = (Nat.ceil Y : ℝ) ^ 8 := by ring
    have htargetPow :
        (Y ^ ((3 : ℝ) / 2)) ^ 6 = Y ^ 9 := by
      rw [← Real.rpow_natCast]
      rw [← Real.rpow_mul hY0]
      norm_num
      rw [Real.rpow_natCast]
    have hy6' : y ^ 6 ≤ (Y ^ ((3 : ℝ) / 2)) ^ 6 := by
      rw [htargetPow]
      exact hy6.trans hceilY
    exact (pow_le_pow_iff_left₀ hy0
      (Real.rpow_nonneg hY0 ((3 : ℝ) / 2)) (by norm_num : (6 : ℕ) ≠ 0)).1 hy6'

/-- Semantic extraction of one diagonal integer stream from the published
zeta-only window cut. The chosen stream is not executable finite witness data. -/
theorem diagonalIntegerWindows_of_zetaWindowGain
    (hgain : ZetaWindowGain) :
    DiagonalIntegerWindows := by
  classical
  have hw : ∀ stage : ℕ,
      HasWindows
        {x : ℝ | Formalism.Gz x ≤ x ^ oddExponent (stageQ 0 stage)}
        ((3 : ℝ) / 2) :=
    fun stage =>
      hasWindows_gz_oddExponent_of_zetaWindowGain hgain (stageQ 0 stage)
  choose Y hY using fun stage =>
    hw stage (max (((stage + 1 : ℕ) : ℝ)) 5)
  refine ⟨0, fun stage => Nat.ceil (Y stage), ?_⟩
  intro stage
  have hstageLower := (hY stage).1
  have hnY : (((stage + 1 : ℕ) : ℝ)) ≤ Y stage :=
    (le_max_left _ _).trans hstageLower
  have hfiveY : (5 : ℝ) ≤ Y stage :=
    (le_max_right _ _).trans hstageLower
  have hYceil : Y stage ≤ (Nat.ceil (Y stage) : ℝ) :=
    Nat.le_ceil (Y stage)
  have hnCeil : stage + 1 ≤ Nat.ceil (Y stage) := by
    exact_mod_cast hnY.trans hYceil
  have hfiveCeil : 5 ≤ Nat.ceil (Y stage) := by
    exact_mod_cast hfiveY.trans hYceil
  constructor
  · exact max_le hnCeil hfiveCeil
  · intro y hy
    have hyOriginal :
        y ∈ Set.Icc (Y stage) ((Y stage) ^ ((3 : ℝ) / 2)) :=
      ceil_integerWindow_mem_threeHalves hfiveY hy
    have hgrowth :
        Formalism.Gz y ≤ y ^ oddExponent (stageQ 0 stage) :=
      (hY stage).2 y hyOriginal.1 hyOriginal.2
    have hy0 : 0 ≤ y := by
      linarith [hyOriginal.1, hfiveY]
    exact (oddPower_le_iff_le_rpow hy0 (stageQ 0 stage)).2 hgrowth

/-- The full published zeta-window cut reaches RH through the extracted
arithmetic stream. This is semantic validation, not finite checker soundness. -/
theorem nativeRH_of_zetaWindowGain_via_diagonal
    (hgain : ZetaWindowGain) :
    _root_.RiemannHypothesis := by
  exact nativeRH_of_diagonalIntegerWindows
    (diagonalIntegerWindows_of_zetaWindowGain hgain)

end PNTCertificate
