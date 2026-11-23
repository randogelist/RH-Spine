import Spine.TopLevel
import Spine.DummyAdmission

#check RHSpine.AdmissionAnchor
#check RHSpine.SealedTopLevelContract

#check RHSpine.DummyAdmission.Witness
#check RHSpine.DummyAdmission.check
#check RHSpine.DummyAdmission.publishedAdmissionAnchor
#check RHSpine.DummyAdmission.check_sound
#check RHSpine.DummyAdmission.w9_check_true
#check RHSpine.DummyAdmission.exists_checked

#print RHSpine.DummyAdmission.check_sound
#print axioms RHSpine.DummyAdmission.publishedAdmissionAnchor
#print axioms RHSpine.DummyAdmission.check_sound
#print axioms RHSpine.DummyAdmission.exists_checked

example : Prop :=
  RHSpine.SealedTopLevelContract

example :
    RHSpine.DummyAdmission.check RHSpine.DummyAdmission.Witness.w9 = true :=
  RHSpine.DummyAdmission.w9_check_true

example :
    RHSpine.DummyAdmission.check RHSpine.DummyAdmission.Witness.w9 = true →
      RHSpine.AdmissionAnchor :=
  RHSpine.DummyAdmission.check_sound RHSpine.DummyAdmission.Witness.w9
