# TEST000001 — conditional GRH Spine candidate

This is a retained transport overlay for the named FD-FC-PGRH project,
not a source change to its top branch and not a final receipt.
It imports the exact upstream Statements module through a pinned dependency.
The source theorem in Main is deliberately not imported or applied.
The two arrows are proved as candidate Lean source and composed into the
conditional root. No global axioms or admissions are inserted. This does
not assert either bridge has compiled or been independently certified.

The project is intended for a small conditional integration build, but Lake
may need to materialize the pinned provider checkout for Statements and
resolve a manifest. The previously materialized 105 GiB zeta cache has a
different provider revision and is not assumed compatible. Do not trigger
an upstream all-target build. Before the first work pass, verify exact
dependency and toolchain availability; if not available, retain this packet.
The legacy service always performs lake update and is permitted only as an
explicit bootstrap work request, not ordinary warm micro-batches.

Original project source commit:
3fd7ad98eba140d63c76cbb7a351477605deddbb
Provider Statements source Git blob:
1cd1bce93344065936b2b392b23306254e0785ef

Finalization must occur against a committed downstream source revision with
an exact Lake manifest and registered endpoints; this overlay cannot be
finalized or published as unconditional proof evidence.
