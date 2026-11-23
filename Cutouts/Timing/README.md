# Published-window local-spine timing

This directory contains audit-only timing instrumentation for the self-contained
published-window spine.

The benchmark runs three exact verification plans from identical copies of the
same WARMBASE candidate state:

1. `baseline`
   - build the conditional cutout target;
   - audit the conditional cutout;
   - build the complete `PublishedWindowSpine` library;
   - audit `PublishedWindowSpine/EndpointTypes.lean`.
2. `full_first`
   - build the complete `PublishedWindowSpine` library first;
   - audit the conditional cutout;
   - audit the endpoint/type/axiom surface.
3. `conditional_first`
   - build `PublishedWindowSpine.ConditionalClosure`;
   - audit the conditional cutout;
   - build the complete library;
   - audit the endpoint/type/axiom surface.

Every eligible strategy must pass the same conditional-cutout and endpoint
audits. The fastest passing strategy is copied back into the cutout channel's
candidate build directory before WARMBASE promotion.

The benchmark records:

- per-step logs;
- millisecond timings in TSV;
- a machine-readable JSON summary;
- a Markdown summary for the GitHub job page;
- the selected strategy name.

The benchmark does not flush the operating-system page cache between strategies.
That is intentional: it measures the actual persistent self-hosted runner
environment. Project build directories are independently seeded from the same
WARMBASE snapshot, so the strategy comparison does not reuse project `.olean`
outputs from an earlier strategy.

This is a cutout/timing lane only:

- no project-authored mathematical Lean source is changed;
- no native Last-Good source SHA is advanced;
- no theorem, Bridge, conditional closure, or seal status is promoted merely by
  winning the timing comparison;
- external successful exact-type and transitive-axiom evidence remains required.

No local Lean, Lake, or kernel execution is permitted or performed.
