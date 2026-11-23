#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "docker_snapshot=UNAVAILABLE"
  exit 0
fi

key="$(bash ops/verifier-cache-key.sh)"
tag="rh-spine-verifier:$key"

if docker image inspect "$tag" >/dev/null 2>&1; then
  echo "docker_snapshot=HIT"
  echo "docker_tag=$tag"
  exit 0
fi

ctx="$(mktemp -d)"
trap 'rm -rf "$ctx"' EXIT
cp lean-toolchain lakefile.toml "$ctx/"
cp ops/Dockerfile.verifier-base "$ctx/Dockerfile"

docker build --tag "$tag" "$ctx"
echo "docker_snapshot=BUILT"
echo "docker_tag=$tag"
