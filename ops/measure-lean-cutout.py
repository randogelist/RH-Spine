#!/usr/bin/env python3
import argparse
import json
import os
import re
from pathlib import Path

IMPORT_RE = re.compile(r"^\s*import\s+(.+?)\s*$")

def physical_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)

def module_names_for(path: Path, repo: Path, package_roots):
    names = []
    try:
        rel = path.relative_to(repo)
        if rel.suffix == ".lean":
            names.append(".".join(rel.with_suffix("").parts))
    except ValueError:
        pass
    for root in package_roots:
        for srcroot in (root, root / "src"):
            try:
                rel = path.relative_to(srcroot)
            except ValueError:
                continue
            if rel.suffix == ".lean":
                names.append(".".join(rel.with_suffix("").parts))
    return names

def imports_of(path: Path):
    out = []
    in_header = True
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = IMPORT_RE.match(line)
            if m:
                # Lean import lines in this project use one module token per item.
                for token in m.group(1).split():
                    if token and not token.startswith("--"):
                        out.append(token)
                continue
            stripped = line.strip()
            if stripped and not stripped.startswith("--") and not stripped.startswith("/-"):
                # Imports are expected in the file header. We still scan full file
                # conservatively, but this flag is retained for future tightening.
                in_header = False
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutout", required=True)
    ap.add_argument("--route-manifest", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-comment", required=True)
    args = ap.parse_args()

    repo = Path.cwd().resolve()
    cutout = (repo / args.cutout).resolve()
    manifest_path = (repo / args.route_manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    package_root = repo / ".lake" / "packages"
    package_roots = [p.resolve() for p in package_root.iterdir() if p.is_dir()] if package_root.exists() else []

    candidates = []
    candidates.extend(repo.rglob("*.lean"))
    for root in package_roots:
        candidates.extend(root.rglob("*.lean"))

    module_map = {}
    for path in candidates:
        rp = path.resolve()
        for name in module_names_for(rp, repo, package_roots):
            # Prefer project-local source over dependency collisions.
            if name not in module_map or str(rp).startswith(str(repo) + os.sep):
                module_map[name] = rp

    visited = set()
    unresolved = set()
    stack = list(imports_of(cutout))

    while stack:
        mod = stack.pop()
        if mod in visited:
            continue
        visited.add(mod)
        path = module_map.get(mod)
        if path is None:
            unresolved.add(mod)
            continue
        for dep in imports_of(path):
            if dep not in visited:
                stack.append(dep)

    files = sorted({module_map[m] for m in visited if m in module_map})
    # The cutout itself is an audit selector and is excluded by definition.
    files = [p for p in files if p != cutout]

    down_lines = sum(physical_lines(p) for p in files)

    prefixes = tuple(manifest.get("project_prefixes", []))
    excludes = tuple(manifest.get("project_exclude_prefixes", []))
    upstream_files = []
    for p in files:
        try:
            rel = p.relative_to(repo).as_posix()
        except ValueError:
            continue
        if prefixes and not rel.startswith(prefixes):
            continue
        if excludes and rel.startswith(excludes):
            continue
        upstream_files.append(p)

    up_lines = sum(physical_lines(p) for p in upstream_files)

    sha = os.environ.get("GITHUB_SHA", "UNKNOWN")
    run = os.environ.get("GITHUB_RUN_ID", "UNKNOWN")
    job = os.environ.get("GITHUB_JOB", "UNKNOWN")

    result = {
        "metric_version": "1.1",
        "metric_id": manifest["metric_id"],
        "route": manifest["route"],
        "theorem": manifest["theorem"],
        "cutout": manifest["cutout"],
        "route_manifest": args.route_manifest,
        "upstream_lines": up_lines,
        "downstream_lines": down_lines,
        "resolved_file_count": len(files),
        "upstream_file_count": len(upstream_files),
        "unresolved_imports": sorted(unresolved),
        "measurement_complete": not unresolved,
        "measured_revision": sha,
        "measured_run": run,
        "measured_job": job,
        "line_unit": "physical_source_lines",
        "toolchain_baseline_excluded": True,
        "resolved_files": [str(p.relative_to(repo)) if str(p).startswith(str(repo)+os.sep) else str(p) for p in files],
        "upstream_files": [str(p.relative_to(repo)) for p in upstream_files],
    }

    Path(args.out_json).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    evidence = "COMPILED" if result["measurement_complete"] else "INCOMPLETE"
    comment = f"""/-!
STRUCTURAL_METRIC_METADATA
metric_version: 1.1
metric_id: {result['metric_id']}
route: {result['route']}
cutout: {result['cutout']}
upstream_lines: {up_lines}
downstream_lines: {down_lines if result['measurement_complete'] else 'UNKNOWN'}
metric_evidence: {evidence}
measured_revision: {sha}
measured_run: {run}
route_manifest: {args.route_manifest}
-/
"""
    Path(args.out_comment).write_text(comment, encoding="utf-8")
    print(json.dumps({k: result[k] for k in [
        "metric_id","upstream_lines","downstream_lines","resolved_file_count",
        "upstream_file_count","unresolved_imports","measurement_complete",
        "measured_revision","measured_run"
    ]}, indent=2))

    if unresolved:
        raise SystemExit("unresolved imports prevent authoritative downstream metric")

if __name__ == "__main__":
    main()
