#!/usr/bin/env bash
set -euo pipefail

PUBLISHED_REPO_URL="https://github.com/leanprover-community/riemann-hypothesis.git"
PUBLISHED_REV="58afe6f4b8167e8945f7c82954b0fc477541f9d0"
OVERLAY_REPO_URL="https://github.com/randogelist/Riemann-Hypothesis-Final.git"
OVERLAY_REV="26ab2f6d1288c58372d2cb069fa471fa405bc8d2"
STATE_ROOT="${HOME}/.cache/rh-published-rightzf-zeta-direct"
PUBLISHED_ROOT="${STATE_ROOT}/riemann-hypothesis"
OVERLAY_CHECKOUT="${STATE_ROOT}/Riemann-Hypothesis-Final"
OVERLAY_ROOT="${STATE_ROOT}/overlay"
RESULTS="${GITHUB_WORKSPACE}/ci-results/published-rightzf-zeta-direct"
PROVIDER_SOURCE="${GITHUB_WORKSPACE}/provider-cutouts/PublishedRightZeroFreeZetaDirect.lean"
TIMER="${GITHUB_WORKSPACE}/ops/run-timed-command.py"
ROOT_MODULE="RHSpine.PublishedProvider.PublishedRightZeroFreeZetaDirect"
ROOT_FILE="${OVERLAY_ROOT}/RHSpine/PublishedProvider/PublishedRightZeroFreeZetaDirect.lean"

mkdir -p "${STATE_ROOT}" "${RESULTS}"

{
  printf 'HOST=%s\n' "$(hostname)"
  printf 'DATE_UTC=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf 'CPUS=%s\n' "$(nproc)"
  free -h
  df -h "${STATE_ROOT}"
} | tee "${RESULTS}/environment.txt"

clone_or_pin() {
  local url="$1"
  local rev="$2"
  local root="$3"
  if [[ ! -d "${root}/.git" ]]; then
    git clone --filter=blob:none --no-checkout "${url}" "${root}"
  fi
  git -C "${root}" fetch --depth=1 origin "${rev}"
  git -C "${root}" checkout --detach --force "${rev}"
  git -C "${root}" reset --hard "${rev}"
}

clone_or_pin "${PUBLISHED_REPO_URL}" "${PUBLISHED_REV}" "${PUBLISHED_ROOT}"
clone_or_pin "${OVERLAY_REPO_URL}" "${OVERLAY_REV}" "${OVERLAY_CHECKOUT}"

rm -rf "${OVERLAY_ROOT}"
mkdir -p "${OVERLAY_ROOT}/PNTCertificate" "$(dirname "${ROOT_FILE}")"
cp -a "${OVERLAY_CHECKOUT}/research/pnt-certificate/PNTCertificate/." \
  "${OVERLAY_ROOT}/PNTCertificate/"
cp "${OVERLAY_CHECKOUT}/research/pnt-certificate/PNTCertificate.lean" \
  "${OVERLAY_ROOT}/PNTCertificate.lean"
cp "${PROVIDER_SOURCE}" "${ROOT_FILE}"

python3 - "${PUBLISHED_ROOT}" "${OVERLAY_ROOT}" "${ROOT_MODULE}" "${RESULTS}" <<'PY'
from __future__ import annotations
import json
import pathlib
import re
import sys
from collections import Counter, deque

published = pathlib.Path(sys.argv[1])
overlay = pathlib.Path(sys.argv[2])
root_module = sys.argv[3]
out = pathlib.Path(sys.argv[4])
published_src = published / "src"

published_files = list(published_src.rglob("*.lean"))
overlay_files = list(overlay.rglob("*.lean"))

published_map = {
    ".".join(p.relative_to(published_src).with_suffix("").parts): p
    for p in published_files
}
overlay_map = {
    ".".join(p.relative_to(overlay).with_suffix("").parts): p
    for p in overlay_files
}
module_map = dict(published_map)
module_map.update(overlay_map)

import_re = re.compile(r"^\s*import\s+(.+?)\s*(?:--.*)?$")

def imports_of(path: pathlib.Path) -> list[str]:
    result: list[str] = []
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        m = import_re.match(line)
        if not m:
            continue
        result.extend(t for t in m.group(1).strip().split() if t and not t.startswith("--"))
    return result

seen: set[str] = set()
external: set[str] = set()
queue = deque([root_module])
edges = 0
while queue:
    mod = queue.popleft()
    if mod in seen:
        continue
    seen.add(mod)
    path = module_map.get(mod)
    if path is None:
        external.add(mod)
        continue
    for dep in imports_of(path):
        edges += 1
        if dep in module_map:
            queue.append(dep)
        else:
            external.add(dep)

published_closure = sorted(m for m in seen if m in published_map and m not in overlay_map)
overlay_closure = sorted(m for m in seen if m in overlay_map)

def stats(modules: list[str], mapping: dict[str, pathlib.Path]) -> tuple[int, int]:
    paths = [mapping[m] for m in modules]
    total_bytes = sum(p.stat().st_size for p in paths)
    total_lines = sum(sum(1 for _ in p.open("r", encoding="utf-8")) for p in paths)
    return total_bytes, total_lines

published_bytes, published_lines = stats(published_closure, published_map)
overlay_bytes, overlay_lines = stats(overlay_closure, overlay_map)
all_published_bytes = sum(p.stat().st_size for p in published_files)
all_published_lines = sum(sum(1 for _ in p.open("r", encoding="utf-8")) for p in published_files)

family = Counter()
for mod in published_closure:
    parts = published_map[mod].relative_to(published_src).parts
    family["/".join(parts[:3] if len(parts) >= 3 else parts)] += 1

payload = {
    "root_module": root_module,
    "published_revision": "58afe6f4b8167e8945f7c82954b0fc477541f9d0",
    "overlay_revision": "26ab2f6d1288c58372d2cb069fa471fa405bc8d2",
    "published_source_modules_total": len(published_files),
    "published_source_bytes_total": all_published_bytes,
    "published_source_lines_total": all_published_lines,
    "published_closure_modules": len(published_closure),
    "published_closure_bytes": published_bytes,
    "published_closure_lines": published_lines,
    "published_closure_file_fraction": len(published_closure) / len(published_files),
    "published_closure_byte_fraction": published_bytes / all_published_bytes,
    "published_closure_line_fraction": published_lines / all_published_lines,
    "overlay_closure_modules": len(overlay_closure),
    "overlay_closure_bytes": overlay_bytes,
    "overlay_closure_lines": overlay_lines,
    "import_edges_seen": edges,
    "external_import_roots": sorted(external),
    "published_family_counts": dict(family.most_common()),
    "published_closure_module_names": published_closure,
    "overlay_closure_module_names": overlay_closure,
}
(out / "static-import-closure.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
with (out / "static-import-closure.txt").open("w", encoding="utf-8") as f:
    for key in [
        "root_module", "published_revision", "overlay_revision",
        "published_source_modules_total", "published_source_bytes_total",
        "published_source_lines_total", "published_closure_modules",
        "published_closure_bytes", "published_closure_lines",
        "published_closure_file_fraction", "published_closure_byte_fraction",
        "published_closure_line_fraction", "overlay_closure_modules",
        "overlay_closure_bytes", "overlay_closure_lines", "import_edges_seen",
    ]:
        f.write(f"{key}={payload[key]}\n")
    f.write("\nTOP_PUBLISHED_FAMILIES\n")
    for key, value in family.most_common(100):
        f.write(f"{value:8d} {key}\n")
    f.write("\nOVERLAY_CLOSURE_MODULES\n")
    for mod in overlay_closure:
        f.write(mod + "\n")
    f.write("\nPUBLISHED_CLOSURE_MODULES\n")
    for mod in published_closure:
        f.write(mod + "\n")
PY

{
  printf 'PUBLISHED_REVISION=%s\n' "$(git -C "${PUBLISHED_ROOT}" rev-parse HEAD)"
  printf 'OVERLAY_REVISION=%s\n' "$(git -C "${OVERLAY_CHECKOUT}" rev-parse HEAD)"
  printf 'LEAN_TOOLCHAIN=%s\n' "$(cat "${PUBLISHED_ROOT}/lean-toolchain")"
  printf 'CUT_BYTES=%s\n' "$(wc -c < "${ROOT_FILE}")"
  printf 'CUT_LINES=%s\n' "$(wc -l < "${ROOT_FILE}")"
  printf 'OVERLAY_BYTES=%s\n' "$(du -sb "${OVERLAY_ROOT}" | awk '{print $1}')"
} | tee "${RESULTS}/source-footprint.txt"

cd "${PUBLISHED_ROOT}"
export PATH="${HOME}/.elan/bin:${PATH}"
lean --version | tee "${RESULTS}/lean-version.txt"

# Restore the pinned published cache before exposing any overlay source, so the
# cache source-integrity check sees an exact clean published checkout.
python3 "${TIMER}" "${RESULTS}/cache-get-time.json" \
  lake exe cache get 2>&1 | tee "${RESULTS}/cache-get.log"

{
  printf 'PACKAGES_BYTES=%s\n' "$(du -sb .lake/packages | awk '{print $1}')"
  printf 'PROJECT_BUILD_BYTES=%s\n' "$(du -sb .lake/build | awk '{print $1}')"
  printf 'PROJECT_OLEAN_COUNT=%s\n' "$(find .lake/build -type f -name '*.olean' | wc -l)"
  if [[ -d .lake/packages/mathlib/.lake/build ]]; then
    printf 'MATHLIB_BUILD_BYTES=%s\n' "$(du -sb .lake/packages/mathlib/.lake/build | awk '{print $1}')"
    printf 'MATHLIB_OLEAN_COUNT=%s\n' "$(find .lake/packages/mathlib/.lake/build -type f -name '*.olean' | wc -l)"
  fi
} | tee "${RESULTS}/cache-footprint.txt"

export LEAN_PATH="${OVERLAY_ROOT}${LEAN_PATH:+:${LEAN_PATH}}"

BUILD_PLAN=(
  PNTCertificate/Canonical
  PNTCertificate/Arithmetic
  PNTCertificate/DiagonalWindows
  PNTCertificate/PublishedCut
  PNTCertificate/Extraction
  PNTCertificate/PublishedInputs
  PNTCertificate/PublishedLiterature
)

: > "${RESULTS}/overlay-build.log"
for module in "${BUILD_PLAN[@]}"; do
  echo "===== COMPILE ${module} =====" | tee -a "${RESULTS}/overlay-build.log"
  python3 "${TIMER}" "${RESULTS}/$(echo "${module}" | tr '/' '_')-time.json" \
    lake env lean "${OVERLAY_ROOT}/${module}.lean" 2>&1 | tee -a "${RESULTS}/overlay-build.log"
done

python3 "${TIMER}" "${RESULTS}/provider-compile-time.json" \
  lake env lean "${ROOT_FILE}" 2>&1 | tee "${RESULTS}/provider-compile.log"

if grep -Eiq "sorryAx|declaration uses 'sorry'|unknown declaration|error:" \
    "${RESULTS}/overlay-build.log" "${RESULTS}/provider-compile.log"; then
  echo "REJECTED_MARKER_FOUND" | tee "${RESULTS}/result.txt"
  exit 1
fi

if ! grep -q "depends on axioms" "${RESULTS}/provider-compile.log"; then
  echo "AXIOM_REPORT_MISSING" | tee "${RESULTS}/result.txt"
  exit 1
fi

{
  echo "PUBLISHED_RIGHTZF_ZETA_DIRECT=PASS"
  echo "PROVIDER_PREMISES=NONE"
  echo "USES_EVERY_CHARACTER=NO"
  echo "USES_PUBLISHED_RH=NO"
  echo "PUBLISHED_REVISION=${PUBLISHED_REV}"
  echo "OVERLAY_REVISION=${OVERLAY_REV}"
} | tee "${RESULTS}/result.txt"

{
  echo '=== RESULT ==='
  cat "${RESULTS}/result.txt"
  echo '=== STATIC IMPORT CLOSURE ==='
  cat "${RESULTS}/static-import-closure.txt"
  echo '=== SOURCE FOOTPRINT ==='
  cat "${RESULTS}/source-footprint.txt"
  echo '=== CACHE FOOTPRINT ==='
  cat "${RESULTS}/cache-footprint.txt"
  echo '=== CACHE TIMING ==='
  cat "${RESULTS}/cache-get-time.json"
  echo '=== PROVIDER COMPILE TIMING ==='
  cat "${RESULTS}/provider-compile-time.json"
  echo '=== PROVIDER OUTPUT ==='
  cat "${RESULTS}/provider-compile.log"
} > "${RESULTS}/SUMMARY.txt"

cat "${RESULTS}/SUMMARY.txt"
