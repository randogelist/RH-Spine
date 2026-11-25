import Statements

/-!
Conditional finite-Dirichlet factorization integration candidate.
The imported DirichletLZerosOnLine is the exact pinned provider proposition.
No import of Main; no assertion of LFunction_eq_zero_re.
-/

set_option autoImplicit false
open scoped BigOperators

namespace FiniteDirichletFactorizationClosure

abbrev FRONTIER_PUBLISHED : Prop := DirichletLZerosOnLine

structure DirichletFactor where
  modulus : ℕ
  nonzero : NeZero modulus
  character : DirichletCharacter ℂ modulus

noncomputable def DirichletFactor.value (d : DirichletFactor) (s : ℂ) : ℂ :=
  letI : NeZero d.modulus := d.nonzero
  DirichletCharacter.LFunction d.character s

def FiniteDirichletFactorizationGRH : Prop :=
  ∀ (n : ℕ) (factors : Fin n → DirichletFactor)
    (correction F : ℂ → ℂ),
    (∀ s, F s = correction s * ∏ i : Fin n, (factors i).value s) →
    (∀ s, 0 < s.re → s.re < 1 → correction s ≠ 0) →
    ∀ s, 0 < s.re → s.re < 1 → F s = 0 → s.re = 1 / 2

theorem FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH :
    FRONTIER_PUBLISHED → FiniteDirichletFactorizationGRH := by
  intro h n factors correction F hfactor hcorrection s h0 h1 hz
  classical
  have hmul : correction s * (∏ i : Fin n, (factors i).value s) = 0 :=
    (hfactor s).symm.trans hz
  have hprod : (∏ i : Fin n, (factors i).value s) = 0 :=
    (mul_eq_zero.mp hmul).resolve_left (hcorrection s h0 h1)
  obtain ⟨i, _, hi⟩ := Finset.prod_eq_zero_iff.mp hprod
  letI : NeZero (factors i).modulus := (factors i).nonzero
  exact h (factors i).modulus (factors i).character s h0 h1
    (by simpa only [DirichletFactor.value] using hi)

theorem FINITE_DIRICHLET_FACTORIZATION_GRH_IMP_FRONTIER_PUBLISHED :
    FiniteDirichletFactorizationGRH → FRONTIER_PUBLISHED := by
  intro h N _ χ s h0 h1 hz
  let d : DirichletFactor := ⟨N, inferInstance, χ⟩
  have hf : ∀ z : ℂ,
      DirichletCharacter.LFunction χ z =
        (1 : ℂ) * ∏ _i : Fin 1, d.value z := by
    intro z
    simp [d, DirichletFactor.value]
  exact h 1 (fun _ => d) (fun _ => 1)
    (fun z => DirichletCharacter.LFunction χ z)
    hf (by intro z hz0 hz1; exact one_ne_zero) s h0 h1 hz

theorem FINITE_DIRICHLET_FACTORIZATION_GRH_IFF_FRONTIER_PUBLISHED :
    FiniteDirichletFactorizationGRH ↔ FRONTIER_PUBLISHED :=
  ⟨FINITE_DIRICHLET_FACTORIZATION_GRH_IMP_FRONTIER_PUBLISHED,
    FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH⟩

theorem conditionalSpine (h : FRONTIER_PUBLISHED) :
    FiniteDirichletFactorizationGRH :=
  FRONTIER_PUBLISHED_IMP_FINITE_DIRICHLET_FACTORIZATION_GRH h

end FiniteDirichletFactorizationClosure
