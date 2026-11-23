#!/usr/bin/env python3
"""Verify that every no-admission spine theorem has only standard Lean axioms."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED = [
    "RHNoAdmissionSpine.conditional_endpoints_compose",
    "RHNoAdmissionSpine.publishedLiteratureInputs",
    "RHNoAdmissionSpine.bridge_publishedInputs_to_windowGain",
    "RHNoAdmissionSpine.bridge_windowGain_to_diagonalWindows",
    "RHNoAdmissionSpine.bridge_diagonalWindows_to_rightHalfPlaneZeroFree",
    "RHNoAdmissionSpine.bridge_rightHalfPlaneZeroFree_to_nativeRH",
    "RHNoAdmissionSpine.conditional_spine_closure",
    "RHNoAdmissionSpine.publishedWindowGain",
    "RHNoAdmissionSpine.publishedDiagonalWindows",
    "RHNoAdmissionSpine.publishedRightHalfPlaneZeroFree",
    "RHNoAdmissionSpine.nativeRH",
]

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: verify_no_admission_audit.py TYPES_LOG", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8", errors="replace")
    failed = False

    for theorem in REQUIRED:
        pattern = re.compile(
            rf"'{re.escape(theorem)}'\s+depends on axioms:\s*\[([^\]]*)\]",
            re.MULTILINE | re.DOTALL,
        )
        match = pattern.search(text)
        if match is None:
            print(f"MISSING_AXIOM_RECORD {theorem}")
            failed = True
            continue

        body = " ".join(match.group(1).split())
        axioms = {item.strip() for item in body.split(",") if item.strip()}
        forbidden = sorted(axioms - ALLOWED)
        if forbidden:
            print(f"FORBIDDEN_AXIOMS {theorem}: {', '.join(forbidden)}")
            failed = True
        else:
            rendered = ", ".join(sorted(axioms)) if axioms else "none"
            print(f"AXIOMS_OK {theorem}: {rendered}")

    if failed:
        return 1

    print("NO_ADMISSION_SPINE_AXIOM_AUDIT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
