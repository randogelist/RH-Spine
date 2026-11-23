import Spine.NoAdmission.Nodes

/-!
# No-admission published-PNT spine bridges

Each theorem has exactly one source node and one destination node. No bridge
accepts an extra mathematical premise, checker result, witness, or certificate.
-/

set_option autoImplicit false
noncomputable section

namespace RHNoAdmissionSpine

/-- B0: the exact published literature package yields the zeta window gain. -/
theorem bridge_publishedInputs_to_windowGain :
    PublishedLiteratureInputs → WindowGainNode := by
  intro h
  rcases h with ⟨O, hV⟩
  exact PNTCertificate.zetaWindowGain_of_literature_of_vWin O hV

/-- B1: the zeta window gain yields one semantic diagonal integer stream. -/
theorem bridge_windowGain_to_diagonalWindows :
    WindowGainNode → DiagonalWindowsNode := by
  intro h
  exact PNTCertificate.diagonalIntegerWindows_of_zetaWindowGain h

/-- B2: the diagonal stream excludes zeta zeros in the open right half-strip. -/
theorem bridge_diagonalWindows_to_rightHalfPlaneZeroFree :
    DiagonalWindowsNode → RightHalfPlaneZeroFreeNode := by
  intro h
  rcases h with ⟨shift, start, hstage⟩
  exact
    PNTCertificate.zeta_ne_zero_right_of_diagonalIntegerWindowsAt
      (shift := shift) (start := start) hstage

/-- B3: right-half-plane zeta nonvanishing closes literal Mathlib RH. -/
theorem bridge_rightHalfPlaneZeroFree_to_nativeRH :
    RightHalfPlaneZeroFreeNode → TerminalRH := by
  intro h
  exact Formalism.VW.rh_of_right h

end RHNoAdmissionSpine
