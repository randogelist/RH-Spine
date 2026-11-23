#!/usr/bin/env bash
set -euo pipefail

schema="rh-spine-verifier-cache-v1"
{
  printf '%s\n' "$schema"
  cat lean-toolchain
  cat lakefile.toml
} | sha256sum | awk '{print $1}'
