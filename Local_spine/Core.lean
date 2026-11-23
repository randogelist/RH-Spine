import Mathlib.NumberTheory.LSeries.RiemannZeta

/-!
# Local chain spine kernel

A small generic five-bridge chain whose terminal node is literal Mathlib
`_root_.RiemannHypothesis`.

This file contains no SOLOBOLO implementation details and imports only the
Mathlib module that defines the root proposition.
-/

set_option autoImplicit false

namespace Local_spine

structure Chain where
  A0 : Prop
  A1 : Prop
  A2 : Prop
  A3 : Prop
  A4 : Prop

namespace Chain

abbrev A5 (_C : Chain) : Prop := _root_.RiemannHypothesis

abbrev Bridge01 (C : Chain) : Prop := C.A0 → C.A1
abbrev Bridge12 (C : Chain) : Prop := C.A1 → C.A2
abbrev Bridge23 (C : Chain) : Prop := C.A2 → C.A3
abbrev Bridge34 (C : Chain) : Prop := C.A3 → C.A4
abbrev Bridge45 (C : Chain) : Prop := C.A4 → _root_.RiemannHypothesis

end Chain

end Local_spine
