import Local_spine.Nodes

/-!
# Local SOLOBOLO chain bridge signatures

Each bridge is exactly A_i -> A_(i+1).
-/

set_option autoImplicit false

namespace Local_spine

abbrev Bridge01 : Prop := A0 → A1
abbrev Bridge12 : Prop := A1 → A2
abbrev Bridge23 : Prop := A2 → A3
abbrev Bridge34 : Prop := A3 → A4
abbrev Bridge45 : Prop := A4 → A5

end Local_spine
