# Rootless cached-mode sidecar (fixed trusted profile)

The v0.2 gateway is untouched. This candidate installs a separate, same-UID
Unix socket service in the runner's private home, using the exact cached-work
plan. Work execution is hard-disabled. Its only accepted operations are
health and a synthetic sandbox smoke; a submit is rejected. The planned
compiler command is fixed to the three source modules and cannot execute in
the inactive revision. It invokes the installed Lean binary directly, never
Lake, and will require a separately authorized work activation.

The sandbox attempts a private user/mount/network/PID/IPC namespace, a new
tmpfs root, read-only selected system libraries, toolchain, exact source and
eight compiled package library paths, and a separate writable output. It
pivots away from the old root, detaches it, remounts root read-only, and drops
capabilities with no-new-privileges before the synthetic process. No runner
home, provider build path or credentials are mounted. A failed test is not
a pass. This is not a security certification or an independently trusted
same-UID service; only reviewed fixed source is in scope.

The workflow installs and starts an inactive service, then checks health,
disabled request rejection and a synthetic smoke. It neither invokes Lean
nor submits a proof request. The existing service and caches are unchanged.
No automatic watchdog/reboot service is installed yet. Post-job liveness,
actual imports, full binary provenance, provider adoption/sync and an
explicit compile authorization remain separate gates.

## v2 repair after run 45538025413

The first inactive sidecar started and rejected submit. Its synthetic smoke
failed at tmpfs root remount: fsconfig rejected host UID 1001 in the user
namespace. v2 uses explicit namespace-local uid=0,gid=0 in the root tmpfs
mount/remount. It also moves the write-rejection test to a disposable
read-only fixture rather than attempting a write against actual staged source.
The earlier inactive instance is retained, not overwritten or restarted.
Both versions remain compilation-disabled. This repair is not a proof pass.

## v3 repair after run 45538144833

Explicit uid/gid did not fix the util-linux tmpfs reconfiguration path.
Use remount,bind,ro to change only the per-mount VFS flags of the new
root. Check ST_RDONLY before dropping capabilities. All source/dependency
mounts remain read-only, and only disposable synthetic files are used to
check rejected writes. v3 is a new inactive lane; previous results retained.
