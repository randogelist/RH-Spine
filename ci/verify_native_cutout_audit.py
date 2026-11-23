#!/usr/bin/env python3
"""Verify standard-only axioms for the premise-free native cutout ladder."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = [
    "RHNoAdmissionSpine.publishedLiteratureInputs",
    "RHNoAdmissionSpine.publishedWindowGain",
    "RHNoAdmissionSpine.publishedDiagonalWindows",
    "RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree",
    "RHNoAdmissionSpine.nativeRH",
]

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: verify_native_cutout_audit.py CUTOUT_LOG", file=sys.stderr)
        return 2

    text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
    failed = False

    for theorem in REQUIRED:
        pattern = re.compile(
            rf"'{re.escape(theorem)}'\s+depends on axioms:\s*\[([^\]]*)\]",
            re.MULTILINE | re.DOTALL,
        )
        match = pattern.search(text)
        if match is None:
            print(f"MISSING_NATIVE_AXIOM_RECORD {theorem}")
            failed = True
            continue

        body = " ".join(match.group(1).split())
        axioms = {item.strip() for item in body.split(",") if item.strip()}
        forbidden = sorted(axioms - ALLOWED)
        if forbidden:
            print(f"FORBIDDEN_NATIVE_AXIOMS {theorem}: {', '.join(forbidden)}")
            failed = True
        else:
            rendered = ", ".join(sorted(axioms)) if axioms else "none"
            print(f"NATIVE_AXIOMS_OK {theorem}: {rendered}")

    if failed:
        return 1

    print("NO_ADMISSION_NATIVE_CUTOUT_AUDIT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
