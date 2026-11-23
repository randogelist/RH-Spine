import Spine.NoAdmission.TopLevel

#check RHNoAdmissionSpine.PublishedLiteratureInputs
#check RHNoAdmissionSpine.WindowGainNode
#check RHNoAdmissionSpine.DiagonalWindowsNode
#check RHNoAdmissionSpine.RightHalfPlaneZeroFreeNode
#check RHNoAdmissionSpine.TerminalRH
#check RHNoAdmissionSpine.NoAdmissionSpineContract

#check RHNoAdmissionSpine.Bridge0Endpoint
#check RHNoAdmissionSpine.Bridge1Endpoint
#check RHNoAdmissionSpine.Bridge2Endpoint
#check RHNoAdmissionSpine.Bridge3Endpoint
#check RHNoAdmissionSpine.ConditionalEndpointClosure
#check RHNoAdmissionSpine.conditional_endpoints_compose

#check RHNoAdmissionSpine.publishedLiteratureInputs
#check RHNoAdmissionSpine.bridge_publishedInputs_to_windowGain
#check RHNoAdmissionSpine.bridge_windowGain_to_diagonalWindows
#check RHNoAdmissionSpine.bridge_diagonalWindows_to_rightHalfPlaneZeroFree
#check RHNoAdmissionSpine.bridge_rightHalfPlaneZeroFree_to_nativeRH
#check RHNoAdmissionSpine.conditional_spine_closure
#check RHNoAdmissionSpine.publishedWindowGain
#check RHNoAdmissionSpine.publishedDiagonalWindows
#check RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree
#check RHNoAdmissionSpine.nativeRH

#print RHNoAdmissionSpine.conditional_endpoints_compose
#print RHNoAdmissionSpine.publishedLiteratureInputs
#print RHNoAdmissionSpine.bridge_publishedInputs_to_windowGain
#print RHNoAdmissionSpine.bridge_windowGain_to_diagonalWindows
#print RHNoAdmissionSpine.bridge_diagonalWindows_to_rightHalfPlaneZeroFree
#print RHNoAdmissionSpine.bridge_rightHalfPlaneZeroFree_to_nativeRH
#print RHNoAdmissionSpine.conditional_spine_closure
#print RHNoAdmissionSpine.nativeRH

#print axioms RHNoAdmissionSpine.conditional_endpoints_compose
#print axioms RHNoAdmissionSpine.publishedLiteratureInputs
#print axioms RHNoAdmissionSpine.bridge_publishedInputs_to_windowGain
#print axioms RHNoAdmissionSpine.bridge_windowGain_to_diagonalWindows
#print axioms RHNoAdmissionSpine.bridge_diagonalWindows_to_rightHalfPlaneZeroFree
#print axioms RHNoAdmissionSpine.bridge_rightHalfPlaneZeroFree_to_nativeRH
#print axioms RHNoAdmissionSpine.conditional_spine_closure
#print axioms RHNoAdmissionSpine.publishedWindowGain
#print axioms RHNoAdmissionSpine.publishedDiagonalWindows
#print axioms RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree
#print axioms RHNoAdmissionSpine.nativeRH

example : RHNoAdmissionSpine.ConditionalEndpointClosure :=
  RHNoAdmissionSpine.conditional_endpoints_compose

example :
    RHNoAdmissionSpine.PublishedLiteratureInputs →
      RHNoAdmissionSpine.WindowGainNode :=
  RHNoAdmissionSpine.bridge_publishedInputs_to_windowGain

example :
    RHNoAdmissionSpine.WindowGainNode →
      RHNoAdmissionSpine.DiagonalWindowsNode :=
  RHNoAdmissionSpine.bridge_windowGain_to_diagonalWindows

example :
    RHNoAdmissionSpine.DiagonalWindowsNode →
      RHNoAdmissionSpine.RightHalfPlaneZeroFreeNode :=
  RHNoAdmissionSpine.bridge_diagonalWindows_to_rightHalfPlaneZeroFree

example :
    RHNoAdmissionSpine.RightHalfPlaneZeroFreeNode →
      _root_.RiemannHypothesis :=
  RHNoAdmissionSpine.bridge_rightHalfPlaneZeroFree_to_nativeRH

example : _root_.RiemannHypothesis :=
  RHNoAdmissionSpine.nativeRH
