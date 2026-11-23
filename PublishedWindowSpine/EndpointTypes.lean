import PublishedWindowSpine.Nodes
import PublishedWindowSpine.SourceProducer
import PublishedWindowSpine.Bridges.SourceToWindow
import PublishedWindowSpine.Bridges.WindowToRight
import PublishedWindowSpine.Bridges.RightToRH
import PublishedWindowSpine.ConditionalClosure

/-!
# Exact endpoint and axiom audit surface

Prepared for matching external CI. No status promotion follows from source
preparation alone.
-/

open PublishedWindowSpine

#check PublishedWindowSpine.SourceBundle
#check PublishedWindowSpine.ZetaWindowGain
#check PublishedWindowSpine.RightHalfPlaneZeroFree
#check PublishedWindowSpine.TerminalRH

#check PublishedWindowSpine.publishedSourceBundle
#check PublishedWindowSpine.sourceBundle_to_zetaWindowGain
#check PublishedWindowSpine.zetaWindowGain_to_rightHalfPlaneZeroFree
#check PublishedWindowSpine.rightHalfPlaneZeroFree_to_rh
#check PublishedWindowSpine.conditional_spine_closure
#check PublishedWindowSpine.conditional_root_closure

#print PublishedWindowSpine.publishedSourceBundle
#print PublishedWindowSpine.sourceBundle_to_zetaWindowGain
#print PublishedWindowSpine.zetaWindowGain_to_rightHalfPlaneZeroFree
#print PublishedWindowSpine.rightHalfPlaneZeroFree_to_rh
#print PublishedWindowSpine.conditional_spine_closure

#print axioms PublishedWindowSpine.publishedSourceBundle
#print axioms PublishedWindowSpine.sourceBundle_to_zetaWindowGain
#print axioms PublishedWindowSpine.zetaWindowGain_to_rightHalfPlaneZeroFree
#print axioms PublishedWindowSpine.rightHalfPlaneZeroFree_to_rh
#print axioms PublishedWindowSpine.conditional_spine_closure
#print axioms PublishedWindowSpine.conditional_root_closure

example :
    (PublishedWindowSpine.SourceBundle → PublishedWindowSpine.ZetaWindowGain) →
    (PublishedWindowSpine.ZetaWindowGain →
      PublishedWindowSpine.RightHalfPlaneZeroFree) →
    (PublishedWindowSpine.RightHalfPlaneZeroFree →
      _root_.RiemannHypothesis) →
    PublishedWindowSpine.SourceBundle →
    _root_.RiemannHypothesis :=
  PublishedWindowSpine.conditional_spine_closure
