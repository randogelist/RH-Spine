import Spine.Nodes
import PNTCertificate.PublishedLiterature

/-!
# Structural prefix nodes

This module defines the witness-free structural prefix that feeds the already
sealed RH-Spine entry socket.

The canonical sealed socket remains:

  RHSpine.AdmissionAnchor -> _root_.RiemannHypothesis

The new structural prefix is:

  S0 -> S1 -> S2 -> AdmissionAnchor

with:
  S0 = published literature bundle + VWin,
  S1 = zeta quantitative window gain,
  S2 = diagonal integer-window stream.

No witness, checker, or certificate object occurs in these node definitions.
-/

set_option autoImplicit false
noncomputable section

namespace RHSpine.Structural

/-- S0: exact published structural source package sufficient to invoke the
literature-to-zeta-window theorem. -/
def S0 : Prop :=
  Nonempty UpperTheory.LiteratureTheorems.OpenLiteratureStatements ∧
    UpperTheory.Top.VWin

/-- S1: zeta-specialized quantitative critical-window gain. -/
abbrev S1 : Prop :=
  PNTCertificate.ZetaWindowGain

/-- S2: cofinal diagonal integer critical-window stream. -/
abbrev S2 : Prop :=
  PNTCertificate.DiagonalIntegerWindows

end RHSpine.Structural
