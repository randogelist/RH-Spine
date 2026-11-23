#!/usr/bin/env bash
set -euo pipefail

# RH-Spine netcup runner bootstrap.
# Run ONCE on the disposable netcup CI host as root.
#
# Required:
#   export GITHUB_ADMIN_TOKEN='...'
#
# For a fine-grained PAT, grant randogelist/RH-Spine:
#   Administration: Read and write
#
# The PAT is used only to request one-hour runner registration tokens.
# It is never written to disk by this script.

REPO_OWNER="randogelist"
REPO_NAME="RH-Spine"
REPO_URL="https://github.com/${REPO_OWNER}/${REPO_NAME}"
API="https://api.github.com/repos/${REPO_OWNER}/${REPO_NAME}"
RUNNER_VERSION="2.338.2"
RUNNER_SHA256="baebf204307bac6193480852732f0aba2ae97b6c5597c244f4d5558390147c40"
BASE_DIR="/srv/rh-spine-runners"
RUNNER_USER="ghrunner"

: "${GITHUB_ADMIN_TOKEN:?Set GITHUB_ADMIN_TOKEN to a fine-grained PAT with repository Administration write permission}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl jq git tar gzip zstd unzip xz-utils

if ! id "${RUNNER_USER}" >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash "${RUNNER_USER}"
fi

mkdir -p "${BASE_DIR}"
chown "${RUNNER_USER}:${RUNNER_USER}" "${BASE_DIR}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

PKG="${TMP}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"
curl --fail --location --retry 3   "https://github.com/actions/runner/releases/download/v${RUNNER_VERSION}/actions-runner-linux-x64-${RUNNER_VERSION}.tar.gz"   --output "${PKG}"

echo "${RUNNER_SHA256}  ${PKG}" | sha256sum --check -

registration_token() {
  curl --fail --silent --show-error --location     --request POST     --header "Accept: application/vnd.github+json"     --header "Authorization: Bearer ${GITHUB_ADMIN_TOKEN}"     --header "X-GitHub-Api-Version: 2026-03-10"     "${API}/actions/runners/registration-token" |
    jq -er '.token'
}

install_runner() {
  local name="$1"
  local label="$2"
  local dir="${BASE_DIR}/${name}"

  echo "=== Installing ${name} [${label}] ==="

  if [[ -e "${dir}/.runner" ]]; then
    echo "Runner already configured at ${dir}; leaving it unchanged."
    return
  fi

  mkdir -p "${dir}"
  tar -xzf "${PKG}" -C "${dir}"
  chown -R "${RUNNER_USER}:${RUNNER_USER}" "${dir}"

  local reg
  reg="$(registration_token)"

  sudo -u "${RUNNER_USER}" -H bash -lc "
    cd '${dir}'
    ./config.sh \
      --unattended \
      --url '${REPO_URL}' \
      --token '${reg}' \
      --name '${name}' \
      --labels 'rh-spine,${label}' \
      --work '_work' \
      --replace
  "

  (
    cd "${dir}"
    ./svc.sh install "${RUNNER_USER}"
    ./svc.sh start
    ./svc.sh status || true
  )
}

install_runner "rh-spine-main" "rh-spine-main"
install_runner "rh-spine-b0"   "rh-spine-b0"
install_runner "rh-spine-b1"   "rh-spine-b1"
install_runner "rh-spine-b2"   "rh-spine-b2"
install_runner "rh-spine-b3"   "rh-spine-b3"

echo
echo "Five RH-Spine runners are configured."
echo "Expected routing:"
echo "  rh-spine-main -> main"
echo "  rh-spine-b0   -> bridge/diagonal-windows-to-cofinal-riesz"
echo "  rh-spine-b1   -> bridge/cofinal-riesz-to-alltheta-zero-free"
echo "  rh-spine-b2   -> bridge/alltheta-zero-free-to-rhp-zero-free"
echo "  rh-spine-b3   -> bridge/rhp-zero-free-to-rh"
echo
echo "The GITHUB_ADMIN_TOKEN environment variable can now be unset."
