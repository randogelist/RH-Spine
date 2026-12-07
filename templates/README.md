# Bridge-brick templates

These files demonstrate the shape of `BRIDGE_BRICK_PROTOCOL_v1` records.

All-zero hashes, commit IDs, artifact IDs, times, image references and Netcup
URIs are placeholders. The examples are **not evidence**, are not registered
bricks, and must never be promoted or tagged.

The workflow under `templates/workflows/` is deliberately dormant. It does not
run while stored there. Copying it into `.github/workflows/` is a separate,
explicit release-lane action after Netcup finalization infrastructure and the
protected `bridge-promotion` environment are ready.
