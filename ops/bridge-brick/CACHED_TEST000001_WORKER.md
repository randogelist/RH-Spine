# Fixed cached-only work candidate

The static infrastructure run 45534510001 confirmed all nine package Git revisions
and minimum object presence (8,322 Mathlib .olean files). The exact six-file
source packet occupies 10,449 bytes in Netcup's staging area. No dependency
binary was copied. Neither provider build directory is part of the proposed
Lean search path.

The worker is prepared, not installed, not started, and not callable from
the Actions workflow. It requires a dedicated unprivileged Netcup worker
account, read access to the staged files and chosen cache, a root-owned
activation file, a trusted bubblewrap installation and working user/network
namespaces. Administrator review and an independent server-side service
launcher are required. No runner credential or signing key is mounted.
The immutable plan Git blob and source inventory must match the reviewed
activation. The plan itself stays disabled as an archival record; the
separate server-controlled activation authorizes an exact attempt.

The fixed sequence uses only the pinned native Lean binary and three local
modules. No Lake update/build, cache get, Docker, upstream build, or Main
import. A missing import or sandbox failure returns failure with no
fallback. Dependency paths are mounted read-only in the sandbox; the
fresh output directory is separate. This does not provide complete
binary provenance or a clean dependency rebuild. A successful work receipt
would be a mutable-work-level result only, with theorem/axiom logs requiring
review. It cannot authorize final publication.

Provider amendment adoption, explicit downstream sync, worker deployment
and capability validation remain pending. Do not place the activation
example in the live configuration or set its flags merely to pass checks.
