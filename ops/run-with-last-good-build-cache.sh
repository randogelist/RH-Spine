#!/usr/bin/env bash
set -euo pipefail

if [[ "$#" -eq 0 ]]; then
  echo "usage: $0 <command> [args...]" >&2
  exit 2
fi

key="$(bash ops/verifier-cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
channel="${RH_VERIFIER_CHANNEL:-${GITHUB_REF_NAME:-local}}"
safe_channel="$(printf '%s' "$channel" | tr '/: @' '____' | tr -cd 'A-Za-z0-9._-')"
base="$root/project/$key/$safe_channel"
last="$base/last-good"
run="$base/run-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
lock="$base.lock"

mkdir -p "$base"
exec 8>"$lock"
flock 8

rm -rf "$run"
mkdir -p "$run"

if [[ -d "$last" ]]; then
  echo "project_last_good_cache=HIT"
  if [[ -f "$base/LAST_GOOD_SOURCE_SHA" ]]; then
    echo "project_last_good_source_sha=$(cat "$base/LAST_GOOD_SOURCE_SHA")"
  fi
  cp -a --reflink=auto "$last/." "$run/"
else
  echo "project_last_good_cache=MISS"
fi

rm -rf .lake/build
mkdir -p .lake
ln -s "$run" .lake/build

set +e
"$@"
status="$?"
set -e

rm -f .lake/build

if [[ "$status" -eq 0 ]]; then
  next="$base/.next-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
  previous="$base/.previous"

  rm -rf "$next" "$previous"
  mv "$run" "$next"
  if [[ -d "$last" ]]; then
    mv "$last" "$previous"
  fi
  mv "$next" "$last"
  rm -rf "$previous"

  ln -s "$last" .lake/build
  if [[ -n "${GITHUB_SHA:-}" ]]; then
    printf '%s\n' "$GITHUB_SHA" > "$base/LAST_GOOD_SOURCE_SHA"
    echo "project_last_good_source_sha=$GITHUB_SHA"
  fi
  echo "project_last_good_cache=PROMOTED"
  du -sh "$last" || true
else
  rm -rf "$run"
  echo "project_last_good_cache=DISCARDED_FAILED_CANDIDATE"
fi

exit "$status"
