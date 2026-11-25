# FINAL-0001 — independent finalizer candidate

Existing exact-source staging and WORK-0002 evidence are unchanged.
Readiness run 45550298099 found 113020 compiled dependency regular files,
6278245046 bytes; 113020 are runner-writable at the host boundary.
The toolchain tree contains 3037354159 regular bytes.
Combined measured regular file bytes: 9315599205.
This is inventory metadata, not proof of dependency binary provenance.
All nine dependency Git revision pins and tracked source cleanliness
matched. Dedicated finalizer account, administrator profile, activation,
attestation, output and distribution bubblewrap were not present.

The disabled finalizer candidate builds all three project modules in
fresh output, checks actual theorem types/axioms, rechecks dependency
contents and exact source, constructs an immutable envelope and signs
only after success. It requires a separately deployed administrator
managed system service and dedicated non-runner identity. The root
controlled dependency snapshot must match a trusted content baseline
established through authenticated build/distribution evidence or separately
reviewed exact dependency rebuild, not merely a hash scan of runner-owned
files. The signer key is not available to the compiler sandbox or relay.
Activation and dependency-attestation examples are intentionally disabled.
No root provisioning, key generation, actual final build or authenticated
final relay is performed by the fixtures. The proposed bwrap isolation
must be tested in the dedicated environment before activation.
The candidate needs review of actual source paths, permissions,
resource limits, service deployment and trusted signer/verifier setup.
It does not implement the independent request/response service or
artifact kernel replay. A newer provider revision is observed but not
adopted. If v1.2.x is adopted, publication requires quarantined artifact
replay with authenticated kernel-check evidence. No publication authorized.
