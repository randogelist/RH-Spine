#!/usr/bin/env bash
set -euo pipefail

# Idempotently scale the RH-Spine self-hosted Linux runner pool to 16 services.
# Existing runners are never removed or reconfigured.
# Must run as root on the verifier host.

REPO_OWNER="randogelist"
REPO_NAME="RH-Spine"
REPO_URL="https://github.com/${REPO_OWNER}/${REPO_NAME}"
RUNNER_VERSION="2.338.2"
RUNNER_SHA256="baebf204307bac6193480852732f0aba2ae97b6c5597c244f4d5558390147c40"
BASE_DIR="/srv/rh-spine-runners"
RUNNER_USER="ghrunner"
TARGET_POOL_SIZE=16

if [[ "$(id -u)" -ne 0 ]]; then
  echo "OBSTRUCTION: scale script requires root." >&2
  exit 20
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "OBSTRUCTION: GitHub CLI is not installed on verifier host." >&2
  exit 21
fi

if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  echo "OBSTRUCTION: root GitHub CLI credential unavailable; cannot mint runner registration tokens." >&2
  exit 22
fi

if ! id "${RUNNER_USER}" >/dev/null 2>&1; then
  echo "OBSTRUCTION: runner user ${RUNNER_USER} does not exist." >&2
  exit 23
fi

mkdir -p "${BASE_DIR}"
chown "${RUNNER_USER}:${RUNNER_USER}" "${BASE_DIR}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PKG="${TMP}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"

curl --fail --location --retry 3   "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"   --output "${PKG}"

echo "${RUNNER_SHA256}  ${PKG}" | sha256sum --check -

registration_token() {
  gh api     --method POST     --header "Accept: application/vnd.github+json"     "repos/${REPO_OWNER}/${REPO_NAME}/actions/runners/registration-token"     --jq '.token'
}

install_runner() {
  local name="$1"
  local dir="${BASE_DIR}/${name}"

  if [[ -e "${dir}/.runner" ]]; then
    echo "PRESENT ${name}"
    return
  fi

  echo "INSTALL ${name}"
  mkdir -p "${dir}"
  tar -xzf "${PKG}" -C "${dir}"
  chown -R "${RUNNER_USER}:${RUNNER_USER}" "${dir}"

  local reg
  reg="$(registration_token)"

  sudo -u "${RUNNER_USER}" -H bash -lc "
    cd '${dir}'
    ./config.sh       --unattended       --url '${REPO_URL}'       --token '${reg}'       --name '${name}'       --labels 'rh-spine,rh-spine-worker'       --work '_work'       --replace
  "

  (
    cd "${dir}"
    ./svc.sh install "${RUNNER_USER}"
    ./svc.sh start
    ./svc.sh status
  )
}

# Existing canonical five:
#   rh-spine-main
#   rh-spine-b0
#   rh-spine-b1
#   rh-spine-b2
#   rh-spine-b3
#
# Add eleven generic workers => sixteen total.
for n in $(seq -w 5 15); do
  install_runner "rh-spine-w${n}"
done

configured="$(find "${BASE_DIR}" -mindepth 2 -maxdepth 2 -name .runner -printf '%h\n' | sort -u | wc -l)"
echo "configured_runner_services=${configured}"
echo "target_pool_size=${TARGET_POOL_SIZE}"

if [[ "${configured}" -lt "${TARGET_POOL_SIZE}" ]]; then
  echo "OBSTRUCTION: only ${configured}/${TARGET_POOL_SIZE} configured." >&2
  exit 24
fi

echo "RUNNER_POOL_16_CONFIGURED"
