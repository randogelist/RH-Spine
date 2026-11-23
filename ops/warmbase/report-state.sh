#!/usr/bin/env bash
set -euo pipefail

key="$(bash ops/warmbase/cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
channel="${RH_VERIFIER_CHANNEL:-${GITHUB_REF_NAME:-local}}"
safe_channel="$(printf '%s' "$channel" | tr '/: @' '____' | tr -cd 'A-Za-z0-9._-')"
deps="$root/deps/$key"
last="$root/project/$key/$safe_channel/last-good"
frontier_hash="$(sha256sum ops/warmbase/FRONTIER.txt | awk '{print $1}')"
frontier="$deps/WARMED-NO-ADMISSION-PNT-$frontier_hash"

echo "warmbase_schema=rh-spine-warmbase-v1"
echo "warmbase_key=$key"
echo "warmbase_channel=$channel"
echo "warmbase_root=$root"
echo "dependency_cache=$deps"
if [[ -f "$deps/READY" ]]; then
  echo "dependency_cache_state=READY"
  cat "$deps/READY"
else
  echo "dependency_cache_state=MISSING"
fi
if [[ -f "$frontier" ]]; then
  echo "endpoint_frontier_state=WARM"
  cat "$frontier"
else
  echo "endpoint_frontier_state=COLD"
fi
if [[ -d "$last" ]]; then
  echo "last_good_state=PRESENT"
  if [[ -f "$last/WARMBASE-METADATA" ]]; then
    cat "$last/WARMBASE-METADATA"
  fi
  du -sh "$last" || true
else
  echo "last_good_state=ABSENT"
fi
