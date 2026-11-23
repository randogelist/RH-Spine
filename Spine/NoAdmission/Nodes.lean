import PNTCertificate.PublishedLiterature

/-!
# No-admission published-PNT spine nodes

This namespace is structurally independent of the RHSpine admission interface.
It names the exact semantic nodes used by the published quantitative PNT route.
No witness, Boolean checker, or AdmissionAnchor occurs in this spine.
-/

set_option autoImplicit false
noncomputable section

open Complex

namespace RHNoAdmissionSpine

/-- Exact published literature package plus the published VWin input. -/
def PublishedLiteratureInputs : Prop :=
  ∃ O : UpperTheory.LiteratureTheorems.OpenLiteratureStatements,
    UpperTheory.Top.VWin

/-- Quantitative zeta-only Chebyshev-window node. -/
abbrev WindowGainNode : Prop :=
  PNTCertificate.ZetaWindowGain

/-- Noncomputable diagonal integer-window stream node. -/
abbrev DiagonalWindowsNode : Prop :=
  PNTCertificate.DiagonalIntegerWindows

/-- Zeta has no zero strictly to the right of the critical line. -/
def RightHalfPlaneZeroFreeNode : Prop :=
  ∀ s : ℂ,
    (1 : ℝ) / 2 < s.re →
    s ≠ 1 →
    riemannZeta s ≠ 0

/-- Literal Mathlib Riemann-hypothesis endpoint. -/
abbrev TerminalRH : Prop :=
  _root_.RiemannHypothesis

/-- Structural contract of the direct source-to-RH spine. -/
abbrev NoAdmissionSpineContract : Prop :=
  PublishedLiteratureInputs → TerminalRH

end RHNoAdmissionSpine
