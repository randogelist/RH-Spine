import RH_HilbertLimit.CanonicalPowerSums
import RH_HilbertLimit.Spectral
import RH_HilbertLimit.TwoRoutes.RouteOne

set_option autoImplicit false
noncomputable section
open scoped BigOperators Topology

namespace RHSpine.MinimalZetaHVR

/-- The only proposition exchanged between the published provider and HVR. -/
abbrev RightZeroFree : Prop :=
  ∀ s : ℂ,
    (1 : ℝ) / 2 < s.re →
    s ≠ 1 →
    riemannZeta s ≠ 0

/-- Direct zeta-zero-free geometry produces the HVR zero-budget node.

The proof does not invoke `_root_.RiemannHypothesis`, a certificate checker, an
admission object, or the measure/resolvent route. -/
theorem H00_of_rightZeroFree
    (hZF : RightZeroFree) :
    RH_HilbertLimit.TwoRoutes.H00 := by
  let D : RH_HilbertLimit.ActualSpectralCalibration
      AngularMaster.ActualPairIndex :=
    RH_HilbertLimit.canonicalCalibration
      RH_HilbertLimit.canonicalPowerSums

  have hTheta : RH_HilbertLimit.ThetaZerosNonpositive := by
    intro z hz
    have hs :
        AWPIRH.xi ((1 / 2 : ℂ) + Complex.sqrt z) = 0 := hz
    have hnz :
        AWPIRH.NontrivialZero ((1 / 2 : ℂ) + Complex.sqrt z) :=
      (RH_HilbertLimit.xi_zero_iff_nontrivialZero _).mp hs
    have hle : (Complex.sqrt z).re ≤ 0 := by
      by_contra hnot
      have hpos : 0 < (Complex.sqrt z).re := lt_of_not_ge hnot
      have hre :
          (1 : ℝ) / 2 <
            (((1 / 2 : ℂ) + Complex.sqrt z).re) := by
        simp only [Complex.add_re, Complex.ofReal_re]
        linarith
      exact (hZF _ hre hnz.2.2) hnz.1
    have hge : 0 ≤ (Complex.sqrt z).re :=
      Complex.sqrt_re_nonneg z
    have hr : (Complex.sqrt z).re = 0 :=
      le_antisymm hle hge
    have hsq :=
      (RH_HilbertLimit.square_nonpositive_iff_re_zero
        (Complex.sqrt z)).mpr hr
    simpa only [AWPIRH.complex_sqrt_sq] using hsq

  have hNodesNonnegative :
      ∀ i,
        (D.node i).im = 0 ∧
        0 ≤ (D.node i).re := by
    intro i
    exact
      (RH_HilbertLimit.rootOfNode_nonpositive_iff
        D.kappa_pos (D.node_ne_zero i)).mp
          (hTheta _ (D.root_zero i))

  have hNodesSegment :
      ∀ i, RH_HilbertLimit.InUnitSegment (D.node i) := by
    intro i
    refine ⟨(hNodesNonnegative i).1, (hNodesNonnegative i).2, ?_⟩
    have hi := D.re_mass_one.summable.le_tsum i
      (fun j _ => (hNodesNonnegative j).2)
    simpa only [D.re_mass_one.tsum_eq] using hi

  apply RH_HilbertLimit.TwoRoutes.H00_of_actual_weights_nonnegative
  intro N j _hj
  have hs : HasSum
      (fun i =>
        (RH_HilbertLimit.spectralTerm N j (D.node i)).re)
      (RH_HilbertLimit.actualWeight N j) := by
    simpa using Complex.hasSum_re (D.weight_hasSum N j)
  rw [← hs.tsum_eq]
  exact tsum_nonneg
    (fun i =>
      RH_HilbertLimit.spectralTerm_re_nonneg
        (hNodesSegment i) N j)

end RHSpine.MinimalZetaHVR
