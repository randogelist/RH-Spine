#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.elan/bin:$PATH"

key="$(bash ops/warmbase/cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
cache="$root/deps/$key"
frontier_hash="$(sha256sum ops/warmbase/FRONTIER.txt | awk '{print $1}')"
marker="$cache/WARMED-NO-ADMISSION-PNT-$frontier_hash"
lock="$cache/WARM-NO-ADMISSION-PNT-$frontier_hash.lock"

if [[ ! -f "$cache/READY" ]]; then
  echo "WARMBASE dependency cache is not attached." >&2
  exit 2
fi

exec 9>"$lock"
flock 9

if [[ -f "$marker" ]]; then
  echo "warmbase_endpoint_frontier=HIT"
  cat "$marker"
  exit 0
fi

echo "warmbase_endpoint_frontier=MISS"
mapfile -t targets < <(grep -vE '^[[:space:]]*(#|$)' ops/warmbase/FRONTIER.txt)
if [[ "${#targets[@]}" -eq 0 ]]; then
  echo "WARMBASE frontier is empty." >&2
  exit 2
fi

rm -rf .lake/build
start="$(date +%s)"
lake build "${targets[@]}"
finish="$(date +%s)"
rm -rf .lake/build

{
  echo "schema=rh-spine-warmbase-v1"
  echo "key=$key"
  echo "frontier_hash=$frontier_hash"
  echo "warmed_utc=$(date -u +%FT%TZ)"
  echo "warm_seconds=$((finish-start))"
  echo "target_count=${#targets[@]}"
} > "$marker"

cat "$marker"
du -sh "$cache" || true
