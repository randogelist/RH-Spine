#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.elan/bin:$PATH"

key="$(bash ops/verifier-cache-key.sh)"
root="${RH_VERIFIER_CACHE_ROOT:-$HOME/.cache/rh-spine-verifier}"
cache="$root/deps/$key"
marker="$cache/WARMED-PUBLISHED-WINDOW-DIRECT-v1"
lock="$cache/WARM-PUBLISHED-WINDOW-DIRECT-v1.lock"

if [[ ! -f "$cache/READY" ]]; then
  echo "Dependency cache is not attached/initialized." >&2
  exit 2
fi

exec 9>"$lock"
flock 9

if [[ -f "$marker" ]]; then
  echo "published_window_endpoint_cache=HIT"
  cat "$marker"
  exit 0
fi

echo "published_window_endpoint_cache=MISS"
start="$(date +%s)"

lake build \
  Development.AutomorphicArithmetic.CharacterBoxes.EveryCharacter \
  Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG \
  Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.TopPlug \
  Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.EveryCharacterOfLiteratureOfVWin \
  Development.AutomorphicArithmetic.ThetaCorrespondence.ThetaPairLifts.ThirdPlaceSeries.SiegelEisensteinSecondTermHypotheses \
  Development.AutomorphicArithmetic.AutomorphicVarieties.ModularityArgument.ThresholdArguments.DenseThresholdCases.VwinOfRow \
  Development.AutomorphicArithmetic.Foundations.LocalLanglands.LocalCentralUnits.RecTExists \
  Development.AutomorphicArithmetic.Foundations.GaloisRepresentations.IntegralStructures.RowSrc \
  Formalism.GammaFactorNonvanishing.RhOfRight

finish="$(date +%s)"
{
  echo "key=$key"
  echo "warmed_utc=$(date -u +%FT%TZ)"
  echo "warm_seconds=$((finish-start))"
  echo "targets=published-window-direct-import-frontier-v1"
} > "$marker"

cat "$marker"
du -sh "$cache" || true
