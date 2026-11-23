import Spinal.Spines.Spine_0001.Bottom.Target

noncomputable section

open Set

namespace Spinal.Spine_0001.Bottom

structure A0Witness (ν : PositiveViscosity) where
  initial : T3Initial
  velocity : T3Velocity
  pressure : T3Pressure
  nonanalyticPoint : T3Cover
  nonanalyticComponent : Fin 3

structure A1Witness (ν : PositiveViscosity) extends A0Witness ν where
  initial_is_admissible : InitialAdmissible initial
  velocity_is_periodic : VelocityPeriodic velocity
  pressure_is_periodic : PressurePeriodic pressure
  initial_trace : ∀ x : T3Cover, velocity x 0 = initial x

structure A2Witness (ν : PositiveViscosity) extends A1Witness ν where
  velocity_is_cInfinity : CInfinityVelocityOnT3ClosedHalfSpace velocity
  pressure_is_cInfinity : CInfinityPressureOnT3ClosedHalfSpace pressure

structure A3Witness (ν : PositiveViscosity) extends A2Witness ν where
  solves_positive_time_nse : PositiveTimeUnforcedNSEOnT3 ν velocity pressure

structure A4Witness (ν : PositiveViscosity) extends A3Witness ν where
  not_time_analytic_at_initial_boundary :
    ¬ AnalyticWithinAt ℝ
      (fun t => velocity nonanalyticPoint t nonanalyticComponent)
      (Ici 0) 0

def A0 : Prop := ∀ ν : PositiveViscosity, Nonempty (A0Witness ν)
def A1 : Prop := ∀ ν : PositiveViscosity, Nonempty (A1Witness ν)
def A2 : Prop := ∀ ν : PositiveViscosity, Nonempty (A2Witness ν)
def A3 : Prop := ∀ ν : PositiveViscosity, Nonempty (A3Witness ν)
def A4 : Prop := ∀ ν : PositiveViscosity, Nonempty (A4Witness ν)
abbrev A5 : Prop := T3RegularNonTimeAnalyticUnforcedNSE

end Spinal.Spine_0001.Bottom
