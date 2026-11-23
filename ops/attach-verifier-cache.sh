#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.elan/bin:$PATH"

key="$(bash ops/verifier-cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
cache="$root/deps/$key"
lock="$root/deps/$key.lock"

mkdir -p "$root/deps"

exec 9>"$lock"
flock 9

if [[ ! -f "$cache/READY" ]]; then
  echo "persistent_dependency_cache=MISS"
  tmp="$root/deps/.init-$key-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
  rm -rf "$tmp"
  mkdir -p "$tmp"

  rm -rf .lake/packages
  rm -f lake-manifest.json

  lake update tree
  lake exe cache get

  mv .lake/packages "$tmp/packages"
  cp lake-manifest.json "$tmp/lake-manifest.json"
  {
    echo "schema=rh-spine-verifier-cache-v1"
    echo "key=$key"
    echo "lean_toolchain=$(tr -d '\r\n' < lean-toolchain)"
    echo "created_utc=$(date -u +%FT%TZ)"
  } > "$tmp/READY"

  rm -rf "$cache"
  mv "$tmp" "$cache"
else
  echo "persistent_dependency_cache=HIT"
fi

rm -rf .lake/packages
mkdir -p .lake
ln -s "$cache/packages" .lake/packages
cp "$cache/lake-manifest.json" lake-manifest.json

echo "RH_VERIFIER_CACHE_KEY=$key"
echo "RH_VERIFIER_DEP_CACHE=$cache"
du -sh "$cache" || true
