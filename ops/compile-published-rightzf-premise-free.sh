#!/usr/bin/env bash
set -euo pipefail

PUBLISHED_REPO_URL="https://github.com/leanprover-community/riemann-hypothesis.git"
PUBLISHED_REV="58afe6f4b8167e8945f7c82954b0fc477541f9d0"
STATE_ROOT="${HOME}/.cache/rh-published-rightzf-premise-free"
REPO_ROOT="${STATE_ROOT}/riemann-hypothesis"
RESULTS="${GITHUB_WORKSPACE}/ci-results/published-rightzf-premise-free-compile"
CUT="${GITHUB_WORKSPACE}/provider-cutouts/PublishedRightZeroFreePremiseFree.lean"
TIMER="${GITHUB_WORKSPACE}/ops/run-timed-command.py"

mkdir -p "${STATE_ROOT}" "${RESULTS}"

if [[ ! -d "${REPO_ROOT}/.git" ]]; then
  git clone --filter=blob:none --no-checkout "${PUBLISHED_REPO_URL}" "${REPO_ROOT}"
fi

cd "${REPO_ROOT}"
git fetch --depth=1 origin "${PUBLISHED_REV}"
git checkout --detach --force "${PUBLISHED_REV}"
git reset --hard "${PUBLISHED_REV}"
rm -f src/PublishedRightZeroFreePremiseFree.lean

if [[ -n "$(git status --porcelain --untracked-files=all)" ]]; then
  echo "OBSTRUCTION: published source tree is not clean before cache restore" >&2
  git status --porcelain --untracked-files=all >&2
  exit 21
fi

{
  printf 'HOST=%s\n' "$(hostname)"
  printf 'DATE_UTC=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'REVISION=%s\n' "$(git rev-parse HEAD)"
  printf 'LEAN_TOOLCHAIN=%s\n' "$(cat lean-toolchain)"
  printf 'CUT_BYTES=%s\n' "$(wc -c < "${CUT}")"
  printf 'CUT_LINES=%s\n' "$(wc -l < "${CUT}")"
  printf 'CPUS=%s\n' "$(nproc)"
  free -h
  df -h "${STATE_ROOT}"
} | tee "${RESULTS}/environment.txt"

export PATH="${HOME}/.elan/bin:${PATH}"
lean --version | tee "${RESULTS}/lean-version.txt"

python3 "${TIMER}" "${RESULTS}/cache-get-time.json" \
  lake exe cache get 2>&1 | tee "${RESULTS}/cache-get.log"

{
  printf 'PACKAGES_BYTES=%s\n' "$(du -sb .lake/packages | awk '{print $1}')"
  printf 'PROJECT_BUILD_BYTES=%s\n' "$(du -sb .lake/build | awk '{print $1}')"
  if [[ -d .lake/packages/mathlib/.lake/build ]]; then
    printf 'MATHLIB_BUILD_BYTES=%s\n' "$(du -sb .lake/packages/mathlib/.lake/build | awk '{print $1}')"
  fi
  printf 'PROJECT_OLEAN_COUNT=%s\n' "$(find .lake/build -type f -name '*.olean' | wc -l)"
  printf 'MATHLIB_OLEAN_COUNT=%s\n' "$(find .lake/packages/mathlib/.lake/build -type f -name '*.olean' 2>/dev/null | wc -l)"
} | tee "${RESULTS}/cache-footprint.txt"

python3 "${TIMER}" "${RESULTS}/cut-compile-time.json" \
  lake env lean "${CUT}" 2>&1 | tee "${RESULTS}/cut-compile.log"

{
  echo 'PREMISE_FREE_CUTOUT_COMPILED'
  echo '=== CACHE FOOTPRINT ==='
  cat "${RESULTS}/cache-footprint.txt"
  echo '=== CACHE TIMING ==='
  cat "${RESULTS}/cache-get-time.json"
  echo '=== CUT COMPILE TIMING ==='
  cat "${RESULTS}/cut-compile-time.json"
  echo '=== CUT TYPE AND AXIOMS ==='
  cat "${RESULTS}/cut-compile.log"
} | tee "${RESULTS}/SUMMARY.txt"
