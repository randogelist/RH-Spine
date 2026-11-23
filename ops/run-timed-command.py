#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
import time


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: run-timed-command.py METRICS.json COMMAND [ARG ...]", file=sys.stderr)
        return 2
    metrics_path = sys.argv[1]
    command = sys.argv[2:]
    start_wall = time.monotonic()
    start_cpu = os.times()
    proc = subprocess.Popen(command)
    return_code = proc.wait()
    end_cpu = os.times()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    payload = {
        "command": command,
        "return_code": return_code,
        "wall_seconds": time.monotonic() - start_wall,
        "child_user_seconds": end_cpu.children_user - start_cpu.children_user,
        "child_system_seconds": end_cpu.children_system - start_cpu.children_system,
        "max_rss_kib": usage.ru_maxrss,
        "minor_page_faults": usage.ru_minflt,
        "major_page_faults": usage.ru_majflt,
        "voluntary_context_switches": usage.ru_nvcsw,
        "involuntary_context_switches": usage.ru_nivcsw,
    }
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    return return_code


if __name__ == "__main__":
    raise SystemExit(main())
