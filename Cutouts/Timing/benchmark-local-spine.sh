#!/usr/bin/env bash
set -euo pipefail

out_root="${1:-ci-results/timing}"
mkdir -p "$out_root"

tsv="$out_root/strategy-timings.tsv"
successes="$out_root/successful-strategies.tsv"
: > "$tsv"
: > "$successes"
printf 'strategy\tstep\telapsed_ms\tstatus\n' >> "$tsv"
printf 'strategy\ttotal_ms\n' >> "$successes"

if [[ ! -L .lake/build ]]; then
  echo "Expected .lake/build to be a WARMBASE candidate symlink." >&2
  exit 2
fi

candidate_dir="$(readlink -f .lake/build)"
if [[ -z "$candidate_dir" || ! -d "$candidate_dir" ]]; then
  echo "Unable to resolve the WARMBASE candidate build directory." >&2
  exit 2
fi

candidate_parent="$(dirname "$candidate_dir")"
bench_root="$candidate_parent/timing-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-0}"
base_dir="$bench_root/base"
rm -rf "$bench_root"
mkdir -p "$base_dir"
cp -a --reflink=auto "$candidate_dir/." "$base_dir/"

restore_candidate_link() {
  rm -f .lake/build
  ln -s "$candidate_dir" .lake/build
}

cleanup() {
  restore_candidate_link || true
  rm -rf "$bench_root"
}
trap cleanup EXIT

now_ns() {
  date +%s%N
}

run_step() {
  local strategy="$1"
  local step="$2"
  shift 2

  local safe_step
  safe_step="$(printf '%s' "$step" | tr -c 'A-Za-z0-9._-' '_')"
  local log="$out_root/${strategy}-${safe_step}.log"
  local start_ns end_ns elapsed_ms status

  start_ns="$(now_ns)"
  set +e
  "$@" 2>&1 | tee "$log"
  status="${PIPESTATUS[0]}"
  set -e
  end_ns="$(now_ns)"
  elapsed_ms="$(( (end_ns - start_ns) / 1000000 ))"

  printf '%s\t%s\t%s\t%s\n' \
    "$strategy" "$step" "$elapsed_ms" "$status" >> "$tsv"
  printf 'timing strategy=%s step=%s elapsed_ms=%s status=%s\n' \
    "$strategy" "$step" "$elapsed_ms" "$status"

  return "$status"
}

prepare_strategy_dir() {
  local strategy="$1"
  local dir="$bench_root/$strategy"
  rm -rf "$dir"
  mkdir -p "$dir"
  cp -a --reflink=auto "$base_dir/." "$dir/"
  rm -f .lake/build
  ln -s "$dir" .lake/build
}

run_strategy() {
  local strategy="$1"
  local started finished total_ms
  local ok=1

  prepare_strategy_dir "$strategy"
  started="$(now_ns)"

  case "$strategy" in
    baseline)
      run_step "$strategy" build_cutout \
        lake build Cutouts.Local.PublishedWindowConditionalClosure || ok=0
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_cutout \
          lake env lean Cutouts/Local/PublishedWindowConditionalClosure.lean || ok=0
      fi
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" build_spine \
          lake build PublishedWindowSpine || ok=0
      fi
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_endpoints \
          lake env lean PublishedWindowSpine/EndpointTypes.lean || ok=0
      fi
      ;;

    full_first)
      run_step "$strategy" build_spine \
        lake build PublishedWindowSpine || ok=0
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_cutout \
          lake env lean Cutouts/Local/PublishedWindowConditionalClosure.lean || ok=0
      fi
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_endpoints \
          lake env lean PublishedWindowSpine/EndpointTypes.lean || ok=0
      fi
      ;;

    conditional_first)
      run_step "$strategy" build_conditional \
        lake build PublishedWindowSpine.ConditionalClosure || ok=0
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_cutout \
          lake env lean Cutouts/Local/PublishedWindowConditionalClosure.lean || ok=0
      fi
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" build_spine \
          lake build PublishedWindowSpine || ok=0
      fi
      if [[ "$ok" -eq 1 ]]; then
        run_step "$strategy" audit_endpoints \
          lake env lean PublishedWindowSpine/EndpointTypes.lean || ok=0
      fi
      ;;

    *)
      echo "Unknown timing strategy: $strategy" >&2
      return 2
      ;;
  esac

  finished="$(now_ns)"
  total_ms="$(( (finished - started) / 1000000 ))"
  printf '%s\tTOTAL\t%s\t%s\n' "$strategy" "$total_ms" "$((1 - ok))" >> "$tsv"

  if [[ "$ok" -eq 1 ]]; then
    printf '%s\t%s\n' "$strategy" "$total_ms" >> "$successes"
  fi
}

# Every strategy begins from the identical WARMBASE candidate snapshot. The
# operating-system page cache is intentionally not flushed; this measures the
# real persistent-runner environment rather than an artificial cold machine.
run_strategy baseline
run_strategy full_first
run_strategy conditional_first

best_line="$(tail -n +2 "$successes" | sort -t $'\t' -k2,2n | head -n 1 || true)"
if [[ -z "$best_line" ]]; then
  echo "No timing strategy completed the exact audit surface successfully." >&2
  exit 1
fi

best_strategy="${best_line%%$'\t'*}"
best_total_ms="${best_line#*$'\t'}"
best_dir="$bench_root/$best_strategy"

restore_candidate_link
find "$candidate_dir" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
cp -a --reflink=auto "$best_dir/." "$candidate_dir/"
printf '%s\n' "$best_strategy" > "$out_root/selected-strategy.txt"

python3 - "$tsv" "$out_root/summary.json" "$out_root/summary.md" \
  "$best_strategy" "$best_total_ms" "${GITHUB_SHA:-unknown}" <<'PY'
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

src, out_json, out_md, selected, selected_ms, sha = sys.argv[1:]
rows = list(csv.DictReader(Path(src).open(encoding="utf-8"), delimiter="\t"))
by_strategy = defaultdict(list)
for row in rows:
    row["elapsed_ms"] = int(row["elapsed_ms"])
    row["status"] = int(row["status"])
    by_strategy[row["strategy"]].append(row)

strategies = {}
for name, items in by_strategy.items():
    total = next((r for r in items if r["step"] == "TOTAL"), None)
    strategies[name] = {
        "success": bool(total and total["status"] == 0),
        "total_ms": total["elapsed_ms"] if total else None,
        "steps": [r for r in items if r["step"] != "TOTAL"],
    }

payload = {
    "schema": "published-window-local-spine-timing-v1",
    "revision": sha,
    "selected_strategy": selected,
    "selected_total_ms": int(selected_ms),
    "strategies": strategies,
    "notes": [
        "All strategies start from the same WARMBASE project-state snapshot.",
        "OS page cache is not flushed between strategies.",
        "Selection requires successful conditional-cutout and endpoint audits.",
        "Timing evidence does not promote theorem or Bridge status.",
    ],
}
Path(out_json).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

lines = [
    "## Published-window local-spine timing",
    "",
    f"- revision: `{sha}`",
    f"- selected strategy: **{selected}**",
    f"- selected total: **{int(selected_ms) / 1000:.3f} s**",
    "",
    "| Strategy | Exact audit passed | Total seconds |",
    "|---|---:|---:|",
]
for name in ("baseline", "full_first", "conditional_first"):
    data = strategies.get(name, {})
    total = data.get("total_ms")
    total_text = "—" if total is None else f"{total / 1000:.3f}"
    lines.append(f"| `{name}` | {'yes' if data.get('success') else 'no'} | {total_text} |")

lines.extend([
    "",
    "### Step timings",
    "",
    "| Strategy | Step | Seconds | Status |",
    "|---|---|---:|---:|",
])
for row in rows:
    if row["step"] == "TOTAL":
        continue
    lines.append(
        f"| `{row['strategy']}` | `{row['step']}` | "
        f"{row['elapsed_ms'] / 1000:.3f} | {row['status']} |"
    )

lines.extend([
    "",
    "> All strategies use the same theorem, cutout, endpoint, and axiom-audit surface. "
    "This benchmark changes verifier execution order only.",
])
Path(out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

cat "$out_root/summary.md"
