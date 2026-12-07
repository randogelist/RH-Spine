# TEST000001 — one-time Netcup administrator handoff

Status: PREPARED_NOT_DEPLOYED. This is an operational plan, not a work pass.
Evidence: evidence/infrastructure/NETCUP_WORKER_ISOLATION_PREFLIGHT_45534844220.json (run 45534844220, job 138938802758).
Worker candidate and exact plan are on the bridge-brick protocol patch.

## Measured prerequisites

* Runner UID 1001, ghrunner home mode 0700.
* Staged candidate directory mode 0700, owned by ghrunner.
* Unprivileged user namespace sysctl = 1; max user namespaces = 63760.
* Synthetic unshare --user --map-root-user --net -- /usr/bin/true returned 0.
* /usr/bin/bwrap absent. No synthetic read-only bwrap mount test performed.
* Dedicated netcup-spine-worker account, /etc activation directory/file,
  and /var/lib/netcup-spine-worker/TEST000001 absent.
* systemd-run and Docker CLI present, but their existence does not prove
  authorization to start isolated services or containers.
* newuidmap/newgidmap and Podman absent.

## Administrator-only provisioning (not executed)

The server administrator should use the authenticated Netcup console or
another already-authorized administrative session. Do not place an
administrative password, SSH private key, bearer token, or receipt signing
key in a GitHub request. Do not give the runner broad sudo or Docker access.

1. Install the distribution-maintained bubblewrap package and validate its
   root-owned executable. For Debian/Ubuntu only, the usual package is
   bubblewrap (apt-get install bubblewrap). Check the installed OS first.
2. Provision a dedicated non-login, non-root netcup-spine-worker system
   account, a root-owned activation directory and a dedicated worker output
   directory. Keep the activation disabled pending provider adoption,
   source/worker review and the synthetic isolation test.
3. Arrange narrow read-only access to the pinned source, toolchain and
   selected dependency cache. ghrunner's home and the staging directory are
   private (0700). Do not chmod either tree globally or expose .ssh, .config,
   runner tokens or signing keys. Prefer administrator-managed read-only
   bind mounts at stable worker-facing paths. No copy of the 105 GiB provider
   is necessary. Use only the eight compiled package library directories,
   the pinned toolchain and six staged source files; the old provider build
   directory is excluded. Verify all nine package Git revisions in a trusted
   preflight outside the restricted compiler process. Do not expose unrelated
   package Git configuration/credentials to the compiler.
4. Update the candidate worker's path mapping and plan pin for those
   administrator-owned mount points. The current candidate assumes original
   ghrunner paths and invokes read-only Git revision checks outside bwrap.
   Those assumptions are not yet valid for a new dedicated account.
   A root-managed systemd sandbox with private networking and read-only
   mounts may be evaluated as an alternative; it has not been tested.
5. Run a synthetic non-Lean isolation test under the actual worker identity:
   read-only mounts, writable fresh output, separate network namespace,
   no runner home/token/signing-key visibility. No dependency changes.
6. Adopt the reviewed provider amendment and explicitly synchronize the
   project to the exact adopted commit. Review the immutable work plan,
   authorize the exact source inventory, and enable only the scoped worker
   through a server-owned activation file and independent persistent launcher.
   The transport may submit a request but must not execute the compiler.
7. Only after all preceding gates pass, authorize the Netcup-only
   Statements / ConditionalSpine / Audit work pass. Never use a local or
   GitHub-job Lean fallback. No Lake update/cache restoration/upstream build.
   Finalization and publication remain separate operations.

A successful synthetic namespace probe is not a successful read-only mount,
not a deployed independent worker and not a Lean result. Do not flip
activation flags merely to make a test pass. The current provider and
project branches are unchanged.
