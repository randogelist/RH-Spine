# TEST000001: exact-source, zero-copy Mathlib reuse

The candidate will compile only the exact pinned upstream Statements module,
the conditional Spine, and its audit. The published Main module and the
older provider's Statements.olean are not import inputs.

The upstream source and dependency manifest are copied byte-for-byte from
the pinned Git blobs. All nine package revisions must match one existing
Mathlib dependency environment. The static probe stages a few small source
files and records absolute dependency paths. It does not create a request,
execute a compiler, copy dependency binaries, or establish a read-only mount.

For a separately authorized and isolated Netcup worker, the intended command
sequence uses the pinned native Lean executable, a fresh candidate output
directory, and LEAN_PATH containing ONLY the candidate output directory and
the selected dependency library directories:

    lean --root=<source> -o <output>/Statements.olean -i <output>/Statements.ilean Statements.lean
    lean --root=<source> -o <output>/ConditionalSpine.olean -i <output>/ConditionalSpine.ilean ConditionalSpine.lean
    lean --root=<source> -o <output>/Audit.olean -i <output>/Audit.ilean Audit.lean

The worker must independently revalidate the source inventory and dependency
pins, isolate the cache read-only, and retain diagnostics and hashes. It must
not load the old provider's own .lake/build/lib/lean. No Lake update, package
restore, or dependency build is necessary for this candidate if the static
profile is truly compatible. Actual imports remain untested.

This is an infrastructure/source candidate, not a Lean pass. Provider
adoption and explicit synchronization, worker isolation and authorization
are still required before activation. Finalization of the actual downstream
repository requires exact committed source and the full authenticated
publication envelope. No external theorem witness is admitted by this test.
