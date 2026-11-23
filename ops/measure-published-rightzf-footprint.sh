#!/usr/bin/env bash
set -euo pipefail

PUBLISHED_REPO_URL="https://github.com/leanprover-community/riemann-hypothesis.git"
PUBLISHED_REV="58afe6f4b8167e8945f7c82954b0fc477541f9d0"
STATE_ROOT="${HOME}/.cache/rh-published-rightzf-footprint"
REPO_ROOT="${STATE_ROOT}/riemann-hypothesis"
RESULTS="${GITHUB_WORKSPACE}/ci-results/published-rightzf-footprint"
CUT_REL="src/PNTCertificate/PublishedRightZeroFreeCut.lean"
CUT="${REPO_ROOT}/${CUT_REL}"

mkdir -p "${STATE_ROOT}" "${RESULTS}"

printf 'HOST=%s\n' "$(hostname)" | tee "${RESULTS}/environment.txt"
printf 'DATE_UTC=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "${RESULTS}/environment.txt"
printf 'CPUS=%s\n' "$(nproc)" | tee -a "${RESULTS}/environment.txt"
free -h | tee -a "${RESULTS}/environment.txt"
df -h "${STATE_ROOT}" | tee -a "${RESULTS}/environment.txt"

if [[ ! -d "${REPO_ROOT}/.git" ]]; then
  git clone --filter=blob:none --no-checkout "${PUBLISHED_REPO_URL}" "${REPO_ROOT}"
fi

cd "${REPO_ROOT}"
git fetch --depth=1 origin "${PUBLISHED_REV}"
git checkout --detach --force "${PUBLISHED_REV}"
git reset --hard "${PUBLISHED_REV}"

mkdir -p "$(dirname "${CUT}")"
cat > "${CUT}" <<'LEAN'
import Development.AutomorphicArithmetic.CharacterBoxes.ZeroFreeAllOfTopG

set_option autoImplicit false
noncomputable section

open Complex DirichletCharacter
open Formalism.BasicNotions Formalism.MainNotions Formalism.HC
open Formalism.LFunctionChainParameters.LChain

namespace PNTCertificate

/-- Minimal zeta-only quantitative input retained from the published tree. -/
def ZetaWindowGain : Prop :=
  ChebyshevInequalityAtWindowScale
    (Fam := FamP)
    (core := fun Fm => Fm.toFamCore)
    (Tied := fun Fm => ChainTied Fm)
    ((3 : ℝ) / 2)
    (Level.cyc PChar.one)

/-- The minimal published-to-spine endpoint: quantitative windows imply
right-half-plane zero-freeness for the Riemann zeta function. -/
theorem zeta_ne_zero_right_of_windowGain
    (h : ZetaWindowGain) :
    ∀ s : ℂ, (1 : ℝ) / 2 < s.re → s ≠ 1 → riemannZeta s ≠ 0 := by
  have hz : ZeroFreeOn (fun ψ : PChar => ψ = PChar.one) :=
    zeroFreeOn_of_tiedWin_cyc
      (Fam := FamP)
      (core := fun Fm => Fm.toFamCore)
      (Tied := fun Fm => ChainTied Fm)
      (la := (3 : ℝ) / 2)
      (by norm_num)
      (fun ψ hψ => by
        subst ψ
        exact UpperTheory.Comparison₂.level_gm_le_on_family_scales _)
      (fun ψ hψ => by
        subst ψ
        exact UpperTheory.Comparison₂.formB _)
      (fun ψ hψ => by
        subst ψ
        exact h)
  intro s hs _hs1
  have hL := hz PChar.one rfl s hs
  simpa [PChar.one, LFunction_modOne_eq] using hL

#print PNTCertificate.zeta_ne_zero_right_of_windowGain
#print axioms PNTCertificate.zeta_ne_zero_right_of_windowGain

end PNTCertificate
LEAN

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
        payload = m.group(1).strip()
        for token in payload.split():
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

def stats(paths):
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
family = Counter()
for p in closure_files:
    rel = p.relative_to(src)
    parts = rel.parts
    key = "/".join(parts[:3] if len(parts) >= 3 else parts)
    family[key] += 1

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
    "external_direct_or_transitive_import_names_unresolved_by_project_map": sorted(external),
    "closure_family_counts": dict(family.most_common()),
    "closure_modules": sorted(seen),
}
(out / "static-import-closure.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
with (out / "static-import-closure.txt").open("w", encoding="utf-8") as f:
    for key, value in payload.items():
        if key not in {"closure_modules", "external_direct_or_transitive_import_names_unresolved_by_project_map", "closure_family_counts"}:
            f.write(f"{key}={value}\n")
    f.write("\nTOP_CLOSURE_FAMILIES\n")
    for key, value in family.most_common(40):
        f.write(f"{value:6d} {key}\n")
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
  printf 'SRC_ALL_FILES=%s\n' "$(find src -type f | wc -l)"
  printf 'CUT_BYTES=%s\n' "$(wc -c < "${CUT}")"
  printf 'CUT_LINES=%s\n' "$(wc -l < "${CUT}")"
} | tee "${RESULTS}/source-footprint.txt"

export PATH="${HOME}/.elan/bin:${PATH}"
lean --version | tee "${RESULTS}/lean-version.txt"

CACHE_LOG="${RESULTS}/cache-get.log"
/usr/bin/time -v -o "${RESULTS}/cache-get-time.txt" \
  lake exe cache get 2>&1 | tee "${CACHE_LOG}"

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

/usr/bin/time -v -o "${RESULTS}/lean-deps-time.txt" \
  lake env lean --deps "${CUT_REL}" > "${RESULTS}/lean-deps.txt" 2> "${RESULTS}/lean-deps.stderr.txt" || true

/usr/bin/time -v -o "${RESULTS}/cut-compile-time.txt" \
  lake env lean "${CUT_REL}" 2>&1 | tee "${RESULTS}/cut-compile.log"

python3 - "${REPO_ROOT}" "${RESULTS}" <<'PY'
from __future__ import annotations
import json
import pathlib
import re
import sys

repo = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
static = json.loads((out / "static-import-closure.json").read_text(encoding="utf-8"))
mods = [m for m in static["closure_modules"] if m != "PNTCertificate.PublishedRightZeroFreeCut"]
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
    "largest_cached_modules": sorted(rows, key=lambda x: x["bytes"], reverse=True)[:50],
}
(out / "closure-cache-footprint.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
with (out / "closure-cache-footprint.txt").open("w", encoding="utf-8") as f:
    for k, v in summary.items():
        if k not in {"project_closure_modules_missing_cached_outputs", "largest_cached_modules"}:
            f.write(f"{k}={v}\n")
    f.write("\nLARGEST_CACHED_MODULES\n")
    for row in summary["largest_cached_modules"]:
        f.write(f"{row['bytes']:12d} {row['module']}\n")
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
  cat "${RESULTS}/cache-get-time.txt"
  echo '=== CUT COMPILE TIMING ==='
  cat "${RESULTS}/cut-compile-time.txt"
} > "${RESULTS}/SUMMARY.txt"

cat "${RESULTS}/SUMMARY.txt"
