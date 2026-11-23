import Spine.Local.ActualGP.Nodes

set_option autoImplicit false
noncomputable section

namespace RHSpine.Local.ActualGP

theorem source_to_windowGain : B0 :=
  RHSpine.Structural.s0_to_s1

theorem windowGain_to_rightZeroFree : B1 := by
  intro h
  exact PNTCertificate.zeta_ne_zero_right_of_windowGain h

theorem conditional_spine_closure
    (h01 : B0) (h12 : B1) (h23 : B2) (h34 : B3) :
    G0 → G4 := by
  intro h0
  exact h34 (h23 (h12 (h01 h0)))

theorem conditional_published_rh
    (h23 : B2) (h34 : B3) :
    G4 :=
  conditional_spine_closure
    source_to_windowGain windowGain_to_rightZeroFree h23 h34
    RHSpine.Structural.published_s0

end RHSpine.Local.ActualGP
