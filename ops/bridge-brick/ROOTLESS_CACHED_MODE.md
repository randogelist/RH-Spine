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
