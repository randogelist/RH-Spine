import NavierStokesFeffermanB.IdentityRegister

namespace NavierStokesFeffermanB.IdentityRegister

#check TextbookDirichletGRHFor
#check TextbookGeneralizedRiemannHypothesis
#check DirichletLZerosOnLine
#check TextbookGRHInput
#check TextbookGeneralizedRiemannHypothesis.instantiate
#check TextbookGRHInput.instantiate
#check TextbookGRHInput.zero_re

#check PeriodicNSEBModel
#check NSEB
#check NSE_B
#check PeriodicFeffermanB
#check NSEBInput
#check NSEB.instantiate
#check NSEBInput.instantiate

#print TextbookGeneralizedRiemannHypothesis
#print NSEB

#print axioms TextbookGeneralizedRiemannHypothesis
#print axioms TextbookGRHInput
#print axioms TextbookGeneralizedRiemannHypothesis.instantiate
#print axioms TextbookGRHInput.instantiate
#print axioms TextbookGRHInput.zero_re

#print axioms PeriodicNSEBModel
#print axioms NSEB
#print axioms NSEBInput
#print axioms NSEB.instantiate
#print axioms NSEBInput.instantiate

example
    (hGRH : TextbookGeneralizedRiemannHypothesis)
    {N : ℕ} [NeZero N]
    (χ : DirichletCharacter ℂ N) :
    TextbookDirichletGRHFor χ :=
  TextbookGeneralizedRiemannHypothesis.instantiate hGRH χ

example
    {M : PeriodicNSEBModel}
    (input : NSEBInput M)
    (ν : ℝ)
    (hν : 0 < ν)
    (a : M.Datum)
    (ha : M.isSmoothMeanZeroDivergenceFreeDatum a) :
    ∃! u : M.Solution, M.isGlobalSmoothSolution ν a u :=
  NSEBInput.instantiate input ν hν a ha

end NavierStokesFeffermanB.IdentityRegister
