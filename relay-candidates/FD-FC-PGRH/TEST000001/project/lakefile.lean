import Lake
open Lake DSL

package finiteDirichletFactorizationClosure where
  version := v!"0.1.0"

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @
  "0df444a360eaa60ab8c11dca51a86af692955474"

require tree from git
  "https://github.com/CocoSgt/riemann-hypothesis-lean.git" @
  "7cbf7a0c32fca1badf05931879a37c3f8a2b03b4"

@[default_target]
lean_lib ConditionalSpine
