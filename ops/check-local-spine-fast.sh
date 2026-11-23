#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.elan/bin:$PATH"

root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
channel="${RH_VERIFIER_CHANNEL:-solobolo-local-spine}"
key="$(bash ops/verifier-cache-key.sh)"
safe_channel="$(printf '%s' "$channel" | tr '/: @' '____' | tr -cd 'A-Za-z0-9._-')"
base="$root/project/$key/$safe_channel"
last="$base/last-good"
source_file="$base/LAST_GOOD_SOURCE_SHA"
known_good="${LOCAL_SPINE_KNOWN_GOOD_SHA:-676f565740c29d9a97c67340bf37289fe33b77b6}"

mkdir -p ci-results

if [[ -d "$last" && ! -f "$source_file" ]]; then
  printf '%s\n' "$known_good" > "$source_file"
fi

relevant_unchanged=false
if [[ -d "$last" && -f "$source_file" ]]; then
  source_sha="$(tr -d '\r\n' < "$source_file")"
  if git cat-file -e "$source_sha^{commit}" 2>/dev/null; then
    if git diff --quiet "$source_sha" "$GITHUB_SHA" --       Local_spine.lean Local_spine lakefile.toml lean-toolchain; then
      relevant_unchanged=true
    fi
  fi
fi

if [[ "$relevant_unchanged" == true ]]; then
  echo "local_spine_fast_mode=READONLY_LAST_GOOD" | tee ci-results/local-spine-fast-mode.txt
  rm -rf .lake/build
  mkdir -p .lake
  ln -s "$last" .lake/build
  start="$(date +%s%N)"
  lake env lean Local_spine/EndpointTypes.lean 2>&1 | tee ci-results/local-spine-types.log
  finish="$(date +%s%N)"
else
  echo "local_spine_fast_mode=MINIMAL_MODULE_TRANSACTION" | tee ci-results/local-spine-fast-mode.txt
  start="$(date +%s%N)"
  bash ops/run-with-last-good-build-cache.sh     bash -lc 'set -euo pipefail; lake build Local_spine.ConditionalClosure 2>&1 | tee ci-results/local-spine-build.log; lake env lean Local_spine/EndpointTypes.lean 2>&1 | tee ci-results/local-spine-types.log'
  finish="$(date +%s%N)"
fi

elapsed_ms="$(( (finish-start)/1000000 ))"
echo "local_spine_fast_ms=$elapsed_ms" | tee ci-results/local-spine-fast-timing.txt
grep -F "depends on axioms: [propext, Classical.choice, Quot.sound]" ci-results/local-spine-types.log
