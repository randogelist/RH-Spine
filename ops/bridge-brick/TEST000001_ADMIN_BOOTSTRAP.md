# TEST000001 administrator bootstrap (inactive by design)

The exact staged plan is `7e5fc928fee50d2079a7eefa7b3065f8c1f5377e`. The bootstrap embeds its bytes and
the mapped worker. Review the exact revision, then save the script as
`/root/provision-test000001-admin.py` through the authenticated Netcup console
or your own trusted administrative file transfer. Do not run downloaded code
without reviewing it. Do not give the Actions runner sudo/Docker privileges.

Run on Netcup as root (not on Windows and not in a GitHub job):

    python3 /root/provision-test000001-admin.py --install-bwrap

The flag permits installation of distribution-maintained bubblewrap only if
missing on a Debian/Ubuntu host. Omit it if already installed. The script
checks the host, original plan Git blob, staged source hashes, Lean executable
hash, all nine dependency revisions (as ghrunner), and minimum object counts.
It creates the dedicated non-login user, six-file root-owned source snapshot,
read-only toolchain and eight dependency bind mounts, a separate worker
output directory and root-owned disabled activation. It runs only a synthetic
sandbox probe as the worker account, checking every mount, network namespace,
output write and absence of runner home/activation from the sandbox.

No Lean command, Lake command, Docker command or compiler service is started.
Expected terminal marker, only if actually observed:

    NETCUP_DEDICATED_WORKER_SMOKE_PASS
    NETCUP_WORKER_PROVISIONED_INACTIVE
    LEAN_EXECUTION=NONE

The bind mounts are persistent during the host's running session but not
automatically restored after reboot. Rerun the bootstrap after reboot while
activation is disabled; it refuses unrelated or writable existing mounts.
Partial provisioning may remain if a step fails. Review rather than deleting
or relaxing permissions. The old cache is writable by its owner outside the
read-only worker view; this is not a globally immutable snapshot or independent
binary-content audit. Finalization must use a separately authenticated immutable
environment. No dependency cache is copied or modified by the bootstrap.

This mapped worker avoids access to the runner's mode-0700 home and does not
need package Git metadata inside the sandbox. The root-controlled cache
attestation describes measured Git pins, not complete binary provenance.
The previous worker remains archived and must not be activated for this profile.

Actual provisioning and synthetic smoke remain untested. The new provider
revision has not been adopted, the actual downstream pin is unchanged, and
the activation must stay disabled. A persistent independent request launcher,
scoped result export, provider adoption/sync, exact work authorization and
the finalizer remain subsequent work. This script does not implement them.
