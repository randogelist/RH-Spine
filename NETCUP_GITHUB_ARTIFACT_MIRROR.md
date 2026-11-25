# Netcup GitHub artifact mirror

This patch links exact GitHub Actions artifacts to persistent Netcup storage.
It never invokes Lean, Lake, Docker, or a local kernel.

## Canonical storage

```text
/home/ghrunner/netcup-github-artifacts/
  repos/<owner>__<repo>/artifacts/<artifact-id>-<sha256>/
    github-metadata.json
    mirror-receipt.json
    artifact.zip                 # full-copy mode only
    artifact.zip.sha256          # full-copy mode only
    contents.json                # full-copy mode only
  by-id/<artifact-id>            -> canonical artifact directory
  by-digest/sha256/<digest>      -> canonical artifact directory
  aliases/<alias>                -> canonical artifact directory
```

A separate registry links the GitHub artifact to a compiled Netcup package:

```text
/home/ghrunner/netcup-lean-workbench/github-artifact-links/<package-id>.json
```

The compiled package itself is not modified.

## Storage decision

For each declarative request under `artifact-links/`:

```text
artifact size <= max_full_copy_bytes
and
free space after download >= min_free_reserve_bytes
```

stores the exact GitHub ZIP on Netcup and verifies its SHA-256 against the
GitHub artifact digest. Otherwise the mirror stores an immutable pointer record
with all GitHub metadata, the expected digest, and the reason the archive was
not copied.

This prevents large artifacts from exhausting the Netcup root filesystem.

## Workflow

`.github/workflows/netcup-artifact-mirror.yml` runs on the Netcup self-hosted
runner. It requires only:

```text
actions: read
contents: read
```

The ephemeral `GITHUB_TOKEN` downloads the artifact. No credential is written
to disk or included in a receipt.

## Materialization

A full-copy record can be extracted atomically with:

```bash
bash ops/netcup-github-artifact-mirror/materialize-artifact.sh \
  nseb-endpoints-work-0001-v3 \
  /path/to/destination
```

The materializer verifies the outer ZIP digest, rejects absolute paths,
`..` traversal, and ZIP symlinks, and then extracts into a temporary directory
before an atomic rename.

## Evidence boundary

```text
ARTIFACT_MIRROR_RECEIPT != NETCUP_WORK_PASS
ARTIFACT_MIRROR_RECEIPT != NETCUP_FINAL_PASS
ARTIFACT_MIRROR_RECEIPT != CI_PUBLISHED_BINARY
```

The mirror preserves evidence; it does not promote it.
