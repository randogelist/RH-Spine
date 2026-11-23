#!/usr/bin/env bash
set -euo pipefail

schema="rh-spine-warmbase-v1"
inputs=(
  lean-toolchain
  lakefile.toml
  SOURCE_PIN.json
  ops/warmbase/FRONTIER.txt
)

{
  printf 'schema=%s\n' "$schema"
  for path in "${inputs[@]}"; do
    printf 'path=%s\n' "$path"
    cat "$path"
    printf '\n'
  done
} | sha256sum | awk '{print $1}'
