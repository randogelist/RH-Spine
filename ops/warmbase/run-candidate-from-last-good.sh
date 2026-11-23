#!/usr/bin/env bash
set -euo pipefail

if [[ "$#" -eq 0 ]]; then
  echo "usage: $0 <command> [args...]" >&2
  exit 2
fi

key="$(bash ops/warmbase/cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
channel="${RH_VERIFIER_CHANNEL:-${GITHUB_REF_NAME:-local}}"
safe_channel="$(printf '%s' "$channel" | tr '/: @' '____' | tr -cd 'A-Za-z0-9._-')"
base="$root/project/$key/$safe_channel"
last="$base/last-good"
run="$base/candidate-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
lock="$base.lock"

mkdir -p "$base"
exec 8>"$lock"
flock 8

rm -rf "$run"
mkdir -p "$run"

if [[ -d "$last" ]]; then
  echo "warmbase_last_good=HIT"
  if [[ -f "$base/LAST_GOOD_SOURCE_SHA" ]]; then
    echo "warmbase_last_good_source_sha=$(cat "$base/LAST_GOOD_SOURCE_SHA")"
  fi
  cp -a --reflink=auto "$last/." "$run/"
else
  echo "warmbase_last_good=MISS"
fi

restore_workspace_link() {
  rm -f .lake/build
  if [[ -d "$last" ]]; then
    mkdir -p .lake
    ln -s "$last" .lake/build
  fi
}

cleanup_candidate() {
  rm -f .lake/build
  if [[ -d "$run" ]]; then
    rm -rf "$run"
  fi
  restore_workspace_link
}
trap cleanup_candidate INT TERM HUP

rm -rf .lake/build
mkdir -p .lake
ln -s "$run" .lake/build

set +e
"$@"
status="$?"
set -e

rm -f .lake/build

if [[ "$status" -eq 0 ]]; then
  {
    echo "schema=rh-spine-warmbase-v1"
    echo "key=$key"
    echo "channel=$channel"
    echo "promoted_sha=${GITHUB_SHA:-unknown}"
    echo "promoted_ref=${GITHUB_REF:-unknown}"
    echo "promoted_utc=$(date -u +%FT%TZ)"
  } > "$run/WARMBASE-METADATA"

  next="$base/.next-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
  previous="$base/.previous-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
  rm -rf "$next" "$previous"
  mv "$run" "$next"
  if [[ -d "$last" ]]; then
    mv "$last" "$previous"
  fi
  mv "$next" "$last"
  rm -rf "$previous"

  mkdir -p .lake
  ln -s "$last" .lake/build
  if [[ -n "${GITHUB_SHA:-}" ]]; then
    printf '%s\n' "$GITHUB_SHA" > "$base/LAST_GOOD_SOURCE_SHA"
    echo "warmbase_last_good_source_sha=$GITHUB_SHA"
  fi
  trap - INT TERM HUP
  echo "warmbase_last_good=PROMOTED"
  cat "$last/WARMBASE-METADATA"
  du -sh "$last" || true
else
  rm -rf "$run"
  restore_workspace_link
  trap - INT TERM HUP
  echo "warmbase_candidate=DISCARDED_FAILED_DELTA"
fi

exit "$status"
