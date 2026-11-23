import Spinal.Spines.Spine_0001.Bottom.BridgeSignatures

namespace Spinal.Spine_0001.Bottom

theorem conditional_bottom_closure
    (e000 : E000)
    (e001 : E001)
    (e002 : E002)
    (e003 : E003)
    (e004 : E004) :
    A0 → A5 := by
  intro h0
  exact e004 (e003 (e002 (e001 (e000 h0))))

end Spinal.Spine_0001.Bottom
