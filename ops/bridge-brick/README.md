# Bridge-brick tooling

`verify_bridge_brick.py` is the non-compiling verifier for
`BRIDGE_BRICK_PROTOCOL_v1`.

It uses only the Python standard library and never calls Lean, Lake, Git,
Docker, or the network.

## Canonical brick digest

The brick manifest lists every payload file except `bridge-brick.json` and
`files.sha256`. Entries are sorted by `path`, normalized to objects with exactly
these keys:

```json
{
  "path": "...",
  "role": "...",
  "sha256": "...",
  "size_bytes": 0
}
```

The compact, key-sorted JSON array plus one trailing newline is hashed with
SHA-256. That digest is `brick_sha256`.

`files.sha256` contains the same inventory in lexical path order using:

```text
<sha256><two spaces><path>\n
```

The manifest and checksum file are excluded from the recursive brick digest.
Their own hashes are recorded by the CI publication receipt and final registry
entry.

## Static verification

```bash
python3 ops/bridge-brick/verify_bridge_brick.py \
  --manifest /path/to/brick/bridge-brick.json \
  --root /path/to/brick \
  --release-request /path/to/release-request.json \
  --expected-source-commit <40-char-sha> \
  --receipt-out /path/to/static-verification.json
```

After artifact publication and Netcup mirror verification, the registry can be
verified as well:

```bash
python3 ops/bridge-brick/verify_bridge_brick.py \
  --manifest /path/to/brick/bridge-brick.json \
  --root /path/to/brick \
  --release-request /path/to/release-request.json \
  --registry /path/to/registry-entry.json
```

A passing static verification is not a Netcup final pass and does not compile a
Lean theorem. It verifies only the immutable relationships and hashes already
recorded by the Netcup finalizer.
