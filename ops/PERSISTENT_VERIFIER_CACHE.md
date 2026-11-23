# Persistent RH verifier cache experiment

This branch tests a two-level persistent verifier architecture on the existing
self-hosted RH-Spine Linux runner pool.

## Why this is faster

The published `riemann-hypothesis` dependency is pinned by `lakefile.toml`.
Its source and compiled `.olean` outputs therefore do not need to be rebuilt
for every candidate.

The experiment stores:

1. a shared dependency cache keyed by a SHA-256 hash of
   `lean-toolchain + lakefile.toml`;
2. the resolved `lake-manifest.json`;
3. a warmed published-RH endpoint frontier;
4. a per-channel **last-good** local `.lake/build` cache.

All five Linux runner services use the same machine, so they can share the
dependency cache while still taking jobs from the generic `rh-spine` label.

## Transactional rule

A candidate build receives a copy/reflink of the previous successful project
build cache. The candidate cache is promoted only if the entire compile and
endpoint audit pass. A failed candidate cache is deleted.

This implements the desired "keep the passing verifier state for the next run"
without allowing failed builds to poison future verification.

## Docker layer

`ops/Dockerfile.verifier-base` describes an optional immutable verifier image
containing the pinned Lean toolchain plus the warmed published-RH dependency
frontier. The workflow probes Docker availability and builds this image only
after the ordinary persistent-cache verification passes.

The host-side cache remains the primary mechanism because it requires no Docker
daemon/root access and avoids re-building the same heavy dependency just to
construct the image.

No local Lean execution is performed by ChatGPT. All compilation occurs on the
authorized external self-hosted runner.
