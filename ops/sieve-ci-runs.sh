#!/usr/bin/env bash
set -euo pipefail

repo="${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}"
branch="${GITHUB_REF_NAME:?GITHUB_REF_NAME is required}"
workflow="${CI_SIEVE_WORKFLOW_FILE:-published-window-spine.yml}"
token="${GITHUB_TOKEN:-${GH_TOKEN:-}}"
out_dir="${CI_SIEVE_OUTPUT_DIR:-ci-results}"

if [[ -z "$token" ]]; then
  echo "GITHUB_TOKEN or GH_TOKEN is required" >&2
  exit 2
fi

mkdir -p "$out_dir"
encoded_branch="$(jq -rn --arg v "$branch" '$v|@uri')"
url="https://api.github.com/repos/$repo/actions/workflows/$workflow/runs?branch=$encoded_branch&per_page=100"
raw="$(mktemp)"
trap 'rm -f "$raw"' EXIT

curl --fail --silent --show-error --location \
  --header "Accept: application/vnd.github+json" \
  --header "Authorization: Bearer $token" \
  --header "X-GitHub-Api-Version: 2022-11-28" \
  "$url" > "$raw"

generated_utc="$(date -u +%FT%TZ)"
json_out="$out_dir/ci-run-sieve.json"
md_out="$out_dir/ci-run-sieve.md"

jq \
  --arg repo "$repo" \
  --arg branch "$branch" \
  --arg workflow "$workflow" \
  --arg generated "$generated_utc" '
  .workflow_runs as $runs
  | [
      $runs[]
      | {
          id,
          run_number,
          workflow_id,
          name,
          display_title,
          head_branch,
          head_sha,
          event,
          status,
          conclusion,
          created_at,
          updated_at,
          html_url
        }
    ] as $base
  | [
      $base[] as $r
      | ($base | any(
          .workflow_id == $r.workflow_id
          and .head_branch == $r.head_branch
          and .run_number > $r.run_number
        )) as $has_newer
      | $r + (
          if (($r.conclusion // "") == "cancelled") and $has_newer then
            {sieve_class: "SUPERSEDED_CANCELLED", meaningful: false}
          elif (($r.conclusion // "") == "cancelled") then
            {sieve_class: "UNRESOLVED_CANCELLED", meaningful: true}
          elif $r.status != "completed" then
            {sieve_class: "ACTIVE", meaningful: true}
          else
            {sieve_class: (($r.conclusion // "UNKNOWN") | ascii_upcase), meaningful: true}
          end
        )
    ]
  | sort_by(.run_number)
  | reverse as $classified
  | {
      schema: "rh-spine-ci-run-sieve-v1",
      repository: $repo,
      branch: $branch,
      workflow_file: $workflow,
      generated_utc: $generated,
      rule: "cancelled + newer run of same workflow and branch => superseded and ignored",
      latest_meaningful: ($classified | map(select(.meaningful)) | first // null),
      meaningful_runs: ($classified | map(select(.meaningful))),
      superseded_cancelled: ($classified | map(select(.sieve_class == "SUPERSEDED_CANCELLED"))),
      counts: {
        fetched: ($classified | length),
        meaningful: ($classified | map(select(.meaningful)) | length),
        superseded_cancelled: ($classified | map(select(.sieve_class == "SUPERSEDED_CANCELLED")) | length),
        unresolved_cancelled: ($classified | map(select(.sieve_class == "UNRESOLVED_CANCELLED")) | length)
      }
    }
' "$raw" > "$json_out"

latest_line="$(jq -r '
  if .latest_meaningful == null then
    "none"
  else
    "run #\(.latest_meaningful.run_number) · \(.latest_meaningful.sieve_class) · \(.latest_meaningful.head_sha)"
  end
' "$json_out")"

{
  echo "# RH-Spine CI run sieve"
  echo
  echo "- Repository: \`$repo\`"
  echo "- Branch: \`$branch\`"
  echo "- Workflow: \`$workflow\`"
  echo "- Latest meaningful: $latest_line"
  echo "- Superseded cancellations ignored: $(jq -r '.counts.superseded_cancelled' "$json_out")"
  echo "- Unresolved cancellations retained: $(jq -r '.counts.unresolved_cancelled' "$json_out")"
  echo
  echo "## Meaningful runs"
  jq -r '.meaningful_runs[] | "- #\(.run_number) · \(.sieve_class) · `\(.head_sha)` · \(.html_url)"' "$json_out"
  echo
  echo "## Superseded cancellations"
  jq -r '
    if (.superseded_cancelled | length) == 0 then
      "- none"
    else
      .superseded_cancelled[] | "- #\(.run_number) · `\(.head_sha)` · \(.html_url)"
    end
  ' "$json_out"
} > "$md_out"

cat "$md_out"
