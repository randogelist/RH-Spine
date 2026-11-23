# WARMBASE — published-window direct spine

This branch applies the cross-branch RH-Spine verifier convention named
**WARMBASE**.

Source convention:

- branch: `ci/persistent-verifier-cache`
- revision: `7963304b5175be5123ebac43061f3ea7060d5c71`

## Contract

WARMBASE consists of:

1. a pinned verifier base determined by `lean-toolchain`, `lakefile.toml`, and
   the cache schema;
2. one shared persistent dependency cache under
   `$HOME/.cache/rh-spine-verifier/deps/<key>`;
3. a once-warmed exact published-window external endpoint frontier;
4. a branch-channel-specific `last-good` `.lake/build` state;
5. candidate compilation from a reflink/copy of that last-good state;
6. atomic promotion only after the complete build and endpoint audit pass;
7. deletion of every failed candidate state;
8. an optional immutable Docker verifier image keyed by the same pin hash.

## Branch channel

`RH_VERIFIER_CHANNEL := published-window-direct-v1`

The channel prevents another proof branch from replacing this spine's
last-good project build, while the pinned dependency cache remains reusable by
compatible branches on the same netcup runner host.

## Warmed frontier

The warm stage compiles the exact external imports required by
`PublishedWindowSpine/Nodes.lean` and the terminal RH reflection theorem. It
does not compile or certify the branch-local Bridges by itself.

## Candidate transaction

The candidate command is:

```bash
lake build PublishedWindowSpine
lake env lean PublishedWindowSpine/EndpointTypes.lean
```

Both commands must pass before the candidate `.lake/build` state becomes the
new last-good state. A failed candidate is discarded and cannot contaminate a
later verification run.

## Evidence boundary

WARMBASE is a compilation acceleration and state-integrity mechanism. It does
not promote prepared source to A-tier. A matching external run must still
succeed and its exact theorem types and transitive axiom outputs must be
inspected.

No local Lean, Lake, or kernel execution is permitted or performed by this
branch setup.
