#!/usr/bin/env bash
set -euo pipefail

ORIGINAL="${GITHUB_WORKSPACE}/ops/measure-published-rightzf-footprint.sh"
PATCHED="$(mktemp --suffix=.sh)"
trap 'rm -f "$PATCHED"' EXIT

python3 - "$ORIGINAL" "$PATCHED" <<'PY'
from pathlib import Path
import sys

src = Path(sys.argv[1]).read_text(encoding="utf-8")
replacements = {
'''/usr/bin/time -v -o "${RESULTS}/cache-get-time.txt" \\
  lake exe cache get''': '''python3 "${GITHUB_WORKSPACE}/ops/run-timed-command.py" \\
  "${RESULTS}/cache-get-time.json" lake exe cache get''',
'''/usr/bin/time -v -o "${RESULTS}/lean-deps-time.txt" \\
  lake env lean --deps "${CUT_REL}"''': '''python3 "${GITHUB_WORKSPACE}/ops/run-timed-command.py" \\
  "${RESULTS}/lean-deps-time.json" lake env lean --deps "${CUT_REL}"''',
'''/usr/bin/time -v -o "${RESULTS}/cut-compile-time.txt" \\
  lake env lean "${CUT_REL}"''': '''python3 "${GITHUB_WORKSPACE}/ops/run-timed-command.py" \\
  "${RESULTS}/cut-compile-time.json" lake env lean "${CUT_REL}"''',
'''cat "${RESULTS}/cache-get-time.txt"''': '''cat "${RESULTS}/cache-get-time.json"''',
'''cat "${RESULTS}/cut-compile-time.txt"''': '''cat "${RESULTS}/cut-compile-time.json"''',
}
for old, new in replacements.items():
    if old not in src:
        raise SystemExit(f"expected measurement fragment not found: {old!r}")
    src = src.replace(old, new)
Path(sys.argv[2]).write_text(src, encoding="utf-8")
PY

chmod +x "$PATCHED"
exec "$PATCHED"
