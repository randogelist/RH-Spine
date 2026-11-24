#!/usr/bin/env bash
set -uo pipefail

REQUEST_ID="grh-published-20261124-v1"
EXPECTED_HOST="v2202607376101477840"
SOURCE_REPO="https://github.com/leanprover-community/riemann-hypothesis.git"
SOURCE_COMMIT="40e56bab026552e089d7afcfeff08d2defb9c005"
TARGET_REPO="randogelist/Generalized-Dirichlet-L-Function-Hypothesis"
TARGET_COMMIT="c399936b0b1bba945db1e745dfc03801589d2ba1"
PROVIDER_REPO="https://github.com/randogelist/workflows-paradise.git"
PROVIDER_COMMIT="911540d4d2909ed1a99291b609a07e242167a61a"

OUT="ci-results/netcup-grh-reentry"
mkdir -p "$OUT"
exec > >(tee "$OUT/reentry.log") 2>&1

OBSTRUCTIONS="$OUT/obstructions.tsv"
: > "$OBSTRUCTIONS"
mark_obstruction() {
  printf '%s\t%s\n' "$1" "$2" | tee -a "$OBSTRUCTIONS"
}

now_utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
actual_host="$(hostname 2>/dev/null || printf UNKNOWN)"
run_user="$(id -un)"
run_group="$(id -gn)"

printf 'NETCUP_GRH_REENTRY\n'
printf 'request_id=%s\n' "$REQUEST_ID"
printf 'created_utc=%s\n' "$now_utc"
printf 'runner_name=%s\n' "${RUNNER_NAME:-UNKNOWN}"
printf 'hostname=%s\n' "$actual_host"
printf 'user=%s\n' "$run_user"
printf 'uid=%s\n' "$(id -u)"
printf 'transport_only=true\n'
printf 'lean_execution=FORBIDDEN_IN_THIS_JOB\n'

{
  uname -a || true
  printf '\n'
  id || true
  printf '\n'
  df -h / || true
  printf '\n'
  free -h || true
} > "$OUT/host.txt" 2>&1

host_match=false
if [[ "$actual_host" == "$EXPECTED_HOST" ]]; then
  host_match=true
else
  mark_obstruction "HOST_IDENTITY_MISMATCH" "expected=$EXPECTED_HOST actual=$actual_host"
fi

sudo_ok=false
if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
  sudo_ok=true
fi
printf 'sudo_noninteractive=%s\n' "$sudo_ok"

workspace="$HOME/netcup-work/grh-published-20261124"
workspace_scope="RUNNER_HOME"
if [[ "$sudo_ok" == true ]]; then
  candidate_workspace="/srv/netcup-work/grh-published-20261124"
  if sudo -n install -d -m 0750 -o "$run_user" -g "$run_group" "$candidate_workspace"; then
    workspace="$candidate_workspace"
    workspace_scope="SERVER_PERSISTENT_SRV"
  else
    mark_obstruction "SRV_WORKSPACE_CREATE_FAILED" "$candidate_workspace"
  fi
else
  mark_obstruction "NO_NONINTERACTIVE_SUDO" "root-owned Netcup state cannot be inspected or staged from the runner account"
fi
mkdir -p "$workspace" "$workspace/requests" "$workspace/candidate" "$workspace/repos"
printf 'workspace=%s\nworkspace_scope=%s\n' "$workspace" "$workspace_scope"

cp NETCUP_GRH_STAGE_REQUEST.json "$workspace/requests/$REQUEST_ID.json"
cp GRHAdapter/PublishedTextbookGRH.lean "$workspace/candidate/PublishedTextbookGRH.lean"
sha256sum NETCUP_GRH_STAGE_REQUEST.json GRHAdapter/PublishedTextbookGRH.lean \
  | tee "$OUT/staged-source-sha256.txt"

probe_url() {
  local label="$1"
  local url="$2"
  local result
  printf 'probe=%s url=%s\n' "$label" "$url"
  if result="$(curl --location --fail --silent --show-error --max-time 180 \
      --output /dev/null \
      --write-out '%{http_code}\t%{size_download}\t%{time_total}\t%{speed_download}' \
      "$url" 2>"$OUT/download-$label.stderr")"; then
    printf '%s\t%s\n' "$label" "$result" | tee -a "$OUT/download-speeds.tsv"
  else
    printf '%s\tFAILED\n' "$label" | tee -a "$OUT/download-speeds.tsv"
    mark_obstruction "DOWNLOAD_PROBE_FAILED" "$label"
  fi
}
: > "$OUT/download-speeds.tsv"
probe_url "cloudflare-25mb" "https://speed.cloudflare.com/__down?bytes=25000000"
probe_url "github-published-rh-archive" \
  "https://github.com/leanprover-community/riemann-hypothesis/archive/$SOURCE_COMMIT.tar.gz"

stage_public_repo() {
  local name="$1"
  local url="$2"
  local commit="$3"
  local path="$workspace/repos/$name"
  if [[ ! -d "$path/.git" ]]; then
    rm -rf "$path"
    git clone --filter=blob:none --no-checkout "$url" "$path" \
      >"$OUT/$name-clone.log" 2>&1 || {
        mark_obstruction "PUBLIC_CLONE_FAILED" "$name"
        return 1
      }
  fi
  git -C "$path" fetch --force --depth 1 origin "$commit" \
    >"$OUT/$name-fetch.log" 2>&1 || {
      mark_obstruction "PUBLIC_FETCH_FAILED" "$name@$commit"
      return 1
    }
  git -C "$path" checkout --detach "$commit" \
    >"$OUT/$name-checkout.log" 2>&1 || {
      mark_obstruction "PUBLIC_CHECKOUT_FAILED" "$name@$commit"
      return 1
    }
  git -C "$path" rev-parse HEAD > "$OUT/$name-head.txt"
  git -C "$path" rev-parse 'HEAD^{tree}' > "$OUT/$name-tree.txt"
  git -C "$path" status --porcelain > "$OUT/$name-status.txt"
}

stage_public_repo "published-rh" "$SOURCE_REPO" "$SOURCE_COMMIT" || true
stage_public_repo "workflow-provider" "$PROVIDER_REPO" "$PROVIDER_COMMIT" || true

root_gh_ok=false
if [[ "$sudo_ok" == true ]] && command -v gh >/dev/null 2>&1; then
  if sudo -n -H gh auth status --hostname github.com >/dev/null 2>&1 \
      && sudo -n -H gh repo view "$TARGET_REPO" --json nameWithOwner,visibility \
        > "$OUT/target-repo-access.json" 2> "$OUT/target-repo-access.stderr"; then
    root_gh_ok=true
  fi
fi
printf 'root_github_private_repo_access=%s\n' "$root_gh_ok"

if [[ "$root_gh_ok" == true ]]; then
  target_path="$workspace/repos/target-grh"
  if [[ ! -d "$target_path/.git" ]]; then
    sudo -n rm -rf "$target_path"
    if ! sudo -n -H gh repo clone "$TARGET_REPO" "$target_path" \
        > "$OUT/target-grh-clone.log" 2>&1; then
      mark_obstruction "PRIVATE_TARGET_CLONE_FAILED" "$TARGET_REPO"
    fi
  fi
  if [[ -d "$target_path/.git" ]]; then
    if sudo -n git -C "$target_path" fetch --force --depth 1 origin "$TARGET_COMMIT" \
        > "$OUT/target-grh-fetch.log" 2>&1 \
      && sudo -n git -C "$target_path" checkout --detach "$TARGET_COMMIT" \
        > "$OUT/target-grh-checkout.log" 2>&1; then
      sudo -n git -C "$target_path" rev-parse HEAD > "$OUT/target-grh-head.txt"
      sudo -n git -C "$target_path" rev-parse 'HEAD^{tree}' > "$OUT/target-grh-tree.txt"
      sudo -n git -C "$target_path" status --porcelain > "$OUT/target-grh-status.txt"
      sudo -n chown -R "$run_user:$run_group" "$target_path" || true
    else
      mark_obstruction "PRIVATE_TARGET_EXACT_CHECKOUT_FAILED" "$TARGET_REPO@$TARGET_COMMIT"
    fi
  fi
else
  mark_obstruction "PRIVATE_TARGET_ACCESS_UNAVAILABLE" \
    "noninteractive root GitHub credential for $TARGET_REPO was not available to the Netcup runner"
fi

{
  systemctl list-unit-files --no-pager --no-legend 2>/dev/null \
    | grep -Ei 'netcup|lean|lake|finaliz|forgejo|actions\.runner|work[-_]?queue' || true
} > "$OUT/relevant-systemd-units.txt"

if [[ "$sudo_ok" == true ]]; then
  sudo -n bash -lc '
    for p in /srv /opt /var/lib /root; do
      [ -d "$p" ] || continue
      find "$p" -maxdepth 4 -type d \
        \( -iname "*netcup*" -o -iname "*lean*work*" -o -iname "*finaliz*" \
           -o -iname "*work*queue*" -o -iname "forgejo" -o -iname "RH-Spine" \) \
        -print 2>/dev/null
    done
  ' | sort -u > "$OUT/candidate-server-work-paths.txt"
else
  : > "$OUT/candidate-server-work-paths.txt"
fi

source_staged=false
provider_staged=false
target_staged=false
[[ -s "$OUT/published-rh-head.txt" ]] && grep -qx "$SOURCE_COMMIT" "$OUT/published-rh-head.txt" && source_staged=true
[[ -s "$OUT/workflow-provider-head.txt" ]] && grep -qx "$PROVIDER_COMMIT" "$OUT/workflow-provider-head.txt" && provider_staged=true
[[ -s "$OUT/target-grh-head.txt" ]] && grep -qx "$TARGET_COMMIT" "$OUT/target-grh-head.txt" && target_staged=true

transport_status="STAGED"
if [[ "$host_match" != true || "$source_staged" != true || "$provider_staged" != true || "$target_staged" != true ]]; then
  transport_status="OBSTRUCTED"
fi

export REQUEST_ID now_utc actual_host host_match sudo_ok workspace workspace_scope
export source_staged provider_staged target_staged root_gh_ok transport_status
python3 - "$OUT" <<'PY'
import json
import os
import pathlib
import sys

out = pathlib.Path(sys.argv[1])

def read(name):
    p = out / name
    return p.read_text(errors="replace").strip() if p.exists() else ""

def rows(name):
    text = read(name)
    return [line.split("\t") for line in text.splitlines() if line.strip()]

payload = {
    "schema": "netcup-grh-reentry-result-v1",
    "request_id": os.environ["REQUEST_ID"],
    "created_utc": os.environ["now_utc"],
    "transport_status": os.environ["transport_status"],
    "proof_status": "NOT_EVALUATED",
    "lean_executed_by_transport": False,
    "host": {
        "hostname": os.environ["actual_host"],
        "expected_match": os.environ["host_match"] == "true",
        "runner_name": os.environ.get("RUNNER_NAME", "UNKNOWN"),
        "sudo_noninteractive": os.environ["sudo_ok"] == "true",
    },
    "workspace": {
        "path": os.environ["workspace"],
        "scope": os.environ["workspace_scope"],
    },
    "staged": {
        "published_source": os.environ["source_staged"] == "true",
        "workflow_provider": os.environ["provider_staged"] == "true",
        "private_target": os.environ["target_staged"] == "true",
        "root_private_repo_access": os.environ["root_gh_ok"] == "true",
    },
    "download_probes": rows("download-speeds.tsv"),
    "obstructions": rows("obstructions.tsv"),
    "candidate_classification": "PREPARED_CODE_NOT_VERIFIED_PROOF",
}
(out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(json.dumps(payload, indent=2, sort_keys=True))
PY

cp "$OUT/result.json" "$workspace/reentry-result.json"
cp "$OUT/obstructions.tsv" "$workspace/reentry-obstructions.tsv"
printf '%s\n' "$transport_status" > "$workspace/TRANSPORT_STATUS"

printf 'NETCUP_GRH_REENTRY_COMPLETE status=%s workspace=%s\n' "$transport_status" "$workspace"
