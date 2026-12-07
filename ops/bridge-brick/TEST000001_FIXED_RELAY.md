# TEST000001 — fixed independent Unix-socket relay

Status: PREPARED_NOT_DEPLOYED. This is not an open remote compiler API.
The existing administrator bootstrap creates the disabled activation, worker
account, mapped source and dependencies and runs a synthetic sandbox test.
The v2 bootstrap additionally offers --install-relay. This installs the
root-owned broker/client and systemd socket/service, enables the local socket,
and runs a second synthetic smoke through the actual service as ghrunner.
Activation remains false. No Lean invocation or proof submission is made.

Run the reviewed v2 installer from the authenticated Netcup root console:

    python3 /root/provision-test000001-admin-v2.py --install-bwrap --install-relay

No root credential in GitHub; no sudo or Docker access for the runner.
The service account reads only the approved profile; the socket is mode 0600
and the broker checks peer UID 1001. Only fixed TEST000001 requests are allowed.
No user-supplied paths, commands, source uploads or finalization.

After installation the non-compiling client is at
/usr/local/libexec/netcup-spine-worker/test000001-relay-client.py.
The dormant Actions template is transport-only. Activation requires the exact
adopted provider revision, downstream sync, reviewed isolation and explicit
authorization, all recorded in root-owned activation. The server checks again
when the worker starts. A disabled submit returns BLOCKED. A transport receipt
never promotes proof evidence.

The worker consumes one fixed request once. It writes RUNNING atomically
before launching, refuses duplicates, records terminal state and marks
interrupted jobs on service restart without silently rerunning them. The
broker exports only the identified work receipt and bounded, hash-checked
diagnostics. It does not export proof binaries or sign final receipts.
A repaired candidate requires a new reviewed profile/request ID. General
25/50/100-line incremental overlays and mailbox are subsequent work.

Mounts from the earlier bootstrap remain session-persistent, not automatically
restored after reboot. The socket can return after reboot but a worker must
fail closed if mounts disappear; do not enable compilation before reviewing
persistent mount management. Read-only mounts do not prevent the original
cache owner changing bytes outside the sandbox. No finalizer is implemented.

Actual systemd service context, bwrap, mount and client smoke are untested on
Netcup. This is source preparation, not deployment.
