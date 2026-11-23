#!/usr/bin/env bash
set -euo pipefail

PUBLISHED_REPO_URL="https://github.com/leanprover-community/riemann-hypothesis.git"
PUBLISHED_REV="58afe6f4b8167e8945f7c82954b0fc477541f9d0"
STATE_ROOT="${HOME}/.cache/rh-published-rightzf-premise-free"
REPO_ROOT="${STATE_ROOT}/riemann-hypothesis"
RESULTS="${GITHUB_WORKSPACE}/ci-results/published-rightzf-premise-free"
CUT_REL="src/PublishedRightZeroFreePremiseFree.lean"
CUT="${REPO_ROOT}/${CUT_REL}"
SOURCE_CUT="${GITHUB_WORKSPACE}/provider-cutouts/PublishedRightZeroFreePremiseFree.lean"
TIMER="${GITHUB_WORKSPACE}/ops/run-timed-command.py"

mkdir -p "${STATE_ROOT}" "${RESULTS}"

{
  printf 'HOST=%s\n' "$(hostname)"
  printf 'DATE_UTC=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'CPUS=%s\n' "$(nproc)"
  free -h
  df -h "${STATE_ROOT}"
} | tee "${RESULTS}/environment.txt"

if [[ ! -d "${REPO_ROOT}/.git" ]]; then
  git clone --filter=blob:none --no-checkout "${PUBLISHED_REPO_URL}" "${REPO_ROOT}"
fi

cd "${REPO_ROOT}"
git fetch --depth=1 origin "${PUBLISHED_REV}"
git checkout --detach --force "${PUBLISHED_REV}"
git reset --hard "${PUBLISHED_REV}"
cp "${SOURCE_CUT}" "${CUT}"

python3 - "${REPO_ROOT}" "${CUT_REL}" "${RESULTS}" <<'PY'
from __future__ import annotations
import json
import pathlib
import re
import sys
from collections import Counter, deque

repo = pathlib.Path(sys.argv[1])
root_rel = pathlib.PurePosixPath(sys.argv[2])
out = pathlib.Path(sys.argv[3])
src = repo / "src"

files = list(src.rglob("*.lean"))
module_to_file = {
    ".".join(p.relative_to(src).with_suffix("").parts): p
    for p in files
}
root_mod = ".".join(root_rel.relative_to("src").with_suffix("").parts)
import_re = re.compile(r"^\s*import\s+(.+?)\s*(?:--.*)?$")

def imports_of(path: pathlib.Path) -> list[str]:
    result: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return result
    for line in text.splitlines():
        m = import_re.match(line)
        if not m:
            continue
        for token in m.group(1).strip().split():
            if token and not token.startswith("--"):
                result.append(token)
    return result

seen: set[str] = set()
external: set[str] = set()
queue = deque([root_mod])
edges = 0
while queue:
    mod = queue.popleft()
    if mod in seen:
        continue
    seen.add(mod)
    path = module_to_file.get(mod)
    if path is None:
        external.add(mod)
        continue
    for dep in imports_of(path):
        edges += 1
        if dep in module_to_file:
            queue.append(dep)
        else:
            external.add(dep)

closure_files = [module_to_file[m] for m in sorted(seen) if m in module_to_file]

def stats(paths: list[pathlib.Path]) -> tuple[int, int]:
    total_bytes = sum(p.stat().st_size for p in paths)
    total_lines = 0
    for p in paths:
        try:
            total_lines += sum(1 for _ in p.open("r", encoding="utf-8"))
        except UnicodeDecodeError:
            pass
    return total_bytes, total_lines

closure_bytes, closure_lines = stats(closure_files)
all_bytes, all_lines = stats(files)
top = Counter()
sub = Counter()
for p in closure_files:
    parts = p.relative_to(src).parts
    top[parts[0]] += 1
    sub["/".join(parts[:3] if len(parts) >= 3 else parts)] += 1

payload = {
    "root_module": root_mod,
    "project_revision": "58afe6f4b8167e8945f7c82954b0fc477541f9d0",
    "project_source_files_total": len(files),
    "project_source_bytes_total": all_bytes,
    "project_source_lines_total": all_lines,
    "project_import_closure_modules": len(closure_files),
    "project_import_closure_edges_seen": edges,
    "project_import_closure_bytes": closure_bytes,
    "project_import_closure_lines": closure_lines,
    "project_closure_file_fraction": len(closure_files) / len(files) if files else None,
    "project_closure_byte_fraction": closure_bytes / all_bytes if all_bytes else None,
    "project_closure_line_fraction": closure_lines / all_lines if all_lines else None,
    "top_level_counts": dict(top.most_common()),
    "subfamily_counts": dict(sub.most_common()),
    "external_import_roots": sorted(external),
    "closure_modules": sorted(seen),
}
(out / "static-import-closure.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
with (out / "static-import-closure.txt").open("w", encoding="utf-8") as f:
    for key in [
        "root_module", "project_revision", "project_source_files_total",
        "project_source_bytes_total", "project_source_lines_total",
        "project_import_closure_modules", "project_import_closure_edges_seen",
        "project_import_closure_bytes", "project_import_closure_lines",
        "project_closure_file_fraction", "project_closure_byte_fraction",
        "project_closure_line_fraction",
    ]:
        f.write(f"{key}={payload[key]}\n")
    f.write("\nTOP_LEVEL_COUNTS\n")
    for key, value in top.most_common():
        f.write(f"{value:8d} {key}\n")
    f.write("\nTOP_SUBFAMILIES\n")
    for key, value in sub.most_common(80):
        f.write(f"{value:8d} {key}\n")
    f.write("\nEXTERNAL_IMPORT_ROOTS\n")
    for mod in sorted(external):
        f.write(mod + "\n")
    f.write("\nPROJECT_CLOSURE_MODULES\n")
    for mod in sorted(seen):
        f.write(mod + "\n")
PY

{
  printf 'REVISION=%s\n' "$(git rev-parse HEAD)"
  printf 'LEAN_TOOLCHAIN=%s\n' "$(cat lean-toolchain)"
  printf 'REPO_GIT_BYTES=%s\n' "$(du -sb .git | awk '{print $1}')"
  printf 'REPO_WORKTREE_BYTES_BEFORE_CACHE=%s\n' "$(du -sb --exclude=.git . | awk '{print $1}')"
  printf 'SRC_BYTES=%s\n' "$(du -sb src | awk '{print $1}')"
  printf 'SRC_LEAN_FILES=%s\n' "$(find src -type f -name '*.lean' | wc -l)"
  printf 'CUT_BYTES=%s\n' "$(wc -c < "${CUT}")"
  printf 'CUT_LINES=%s\n' "$(wc -l < "${CUT}")"
} | tee "${RESULTS}/source-footprint.txt"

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
  printf 'REPO_WORKTREE_BYTES_AFTER_CACHE=%s\n' "$(du -sb --exclude=.git . | awk '{print $1}')"
  printf 'PROJECT_OLEAN_COUNT=%s\n' "$(find .lake/build -type f -name '*.olean' | wc -l)"
  printf 'MATHLIB_OLEAN_COUNT=%s\n' "$(find .lake/packages/mathlib/.lake/build -type f -name '*.olean' 2>/dev/null | wc -l)"
} | tee "${RESULTS}/cache-footprint.txt"

python3 "${TIMER}" "${RESULTS}/lean-deps-time.json" \
  lake env lean --deps "${CUT_REL}" > "${RESULTS}/lean-deps.txt" \
  2> "${RESULTS}/lean-deps.stderr.txt" || true

python3 "${TIMER}" "${RESULTS}/cut-compile-time.json" \
  lake env lean "${CUT_REL}" 2>&1 | tee "${RESULTS}/cut-compile.log"

python3 - "${REPO_ROOT}" "${RESULTS}" <<'PY'
from __future__ import annotations
import json
import pathlib
import sys

repo = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
static = json.loads((out / "static-import-closure.json").read_text(encoding="utf-8"))
mods = [m for m in static["closure_modules"] if m != static["root_module"]]
project_build = repo / ".lake" / "build" / "lib" / "lean"
rows = []
total = 0
missing = []
for mod in mods:
    rel = pathlib.Path(*mod.split("."))
    candidates = [
        project_build / rel.with_suffix(".olean"),
        project_build / rel.with_suffix(".ilean"),
    ]
    size = 0
    found = []
    for p in candidates:
        if p.exists():
            size += p.stat().st_size
            found.append(str(p.relative_to(repo)))
    if found:
        rows.append({"module": mod, "bytes": size, "files": found})
        total += size
    else:
        missing.append(mod)
summary = {
    "project_closure_modules_requested": len(mods),
    "project_closure_modules_with_cached_outputs": len(rows),
    "project_closure_cached_olean_ilean_bytes": total,
    "project_closure_modules_missing_cached_outputs": missing,
    "largest_cached_modules": sorted(rows, key=lambda x: x["bytes"], reverse=True)[:100],
}
(out / "closure-cache-footprint.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
with (out / "closure-cache-footprint.txt").open("w", encoding="utf-8") as f:
    for key in [
        "project_closure_modules_requested",
        "project_closure_modules_with_cached_outputs",
        "project_closure_cached_olean_ilean_bytes",
    ]:
        f.write(f"{key}={summary[key]}\n")
    f.write("\nLARGEST_CACHED_MODULES\n")
    for row in summary["largest_cached_modules"]:
        f.write(f"{row['bytes']:14d} {row['module']}\n")
    f.write("\nMISSING_CACHED_OUTPUTS\n")
    for mod in missing:
        f.write(mod + "\n")
PY

{
  echo '=== STATIC IMPORT CLOSURE ==='
  cat "${RESULTS}/static-import-closure.txt"
  echo '=== SOURCE FOOTPRINT ==='
  cat "${RESULTS}/source-footprint.txt"
  echo '=== CACHE FOOTPRINT ==='
  cat "${RESULTS}/cache-footprint.txt"
  echo '=== CLOSURE CACHE FOOTPRINT ==='
  cat "${RESULTS}/closure-cache-footprint.txt"
  echo '=== CACHE TIMING ==='
  cat "${RESULTS}/cache-get-time.json"
  echo '=== CUT COMPILE TIMING ==='
  cat "${RESULTS}/cut-compile-time.json"
} > "${RESULTS}/SUMMARY.txt"

cat "${RESULTS}/SUMMARY.txt"
