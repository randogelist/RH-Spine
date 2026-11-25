#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: patch-worktree-recheckout.py SERVER_PY")

path = pathlib.Path(sys.argv[1])
text = path.read_text(encoding="utf-8")

version_old = 'VERSION = "0.1.0"'
version_new = 'VERSION = "0.1.1"'
if text.count(version_old) != 1:
    raise SystemExit("expected exactly one v0.1.0 version marker")
text = text.replace(version_old, version_new, 1)

old_checkout = '''            clone_start = time.monotonic()
            clone_argv = [
                "git",
                "clone",
                "--shared",
                "--no-checkout",
                str(provider),
                str(checkout),
            ]
            log.write("\\n===== fresh-source-recheckout =====\\n")
            log.write("+ " + " ".join(clone_argv) + "\\n")
            subprocess.run(
                clone_argv,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(checkout), "checkout", "--detach", "--force", PROVIDER_REVISION],
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                check=True,
            )
            clone_elapsed = round(time.monotonic() - clone_start, 3)
            log.write(f"fresh_checkout_elapsed_seconds={clone_elapsed}\\n")
'''

new_checkout = '''            checkout_start = time.monotonic()
            subprocess.run(
                ["git", "-C", str(provider), "worktree", "prune"],
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=120,
                check=True,
            )
            worktree_argv = [
                "git",
                "-C",
                str(provider),
                "worktree",
                "add",
                "--detach",
                "--force",
                str(checkout),
                PROVIDER_REVISION,
            ]
            log.write("\\n===== fresh-source-recheckout =====\\n")
            log.write("+ " + " ".join(worktree_argv) + "\\n")
            subprocess.run(
                worktree_argv,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                check=True,
            )
            checkout_elapsed = round(time.monotonic() - checkout_start, 3)
            log.write(f"fresh_checkout_elapsed_seconds={checkout_elapsed}\\n")
'''

if text.count(old_checkout) != 1:
    raise SystemExit("expected exactly one shared-clone checkout block")
text = text.replace(old_checkout, new_checkout, 1)

old_cleanup = '''        if not req["retain_checkout"] and checkout.parent.exists():
            shutil.rmtree(checkout.parent)
'''

new_cleanup = '''        if not req["retain_checkout"]:
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(provider),
                    "worktree",
                    "remove",
                    "--force",
                    str(checkout),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=300,
                check=False,
            )
            if checkout.parent.exists():
                shutil.rmtree(checkout.parent)
            subprocess.run(
                ["git", "-C", str(provider), "worktree", "prune"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=120,
                check=False,
            )
'''

if text.count(old_cleanup) != 1:
    raise SystemExit("expected exactly one checkout cleanup block")
text = text.replace(old_cleanup, new_cleanup, 1)

path.write_text(text, encoding="utf-8")
print("RIGHTZF_CACHE_RECHECKOUT_SERVER_PATCH=PASS")
print("CHECKOUT_MODE=GIT_WORKTREE")
print("VERSION=0.1.1")
