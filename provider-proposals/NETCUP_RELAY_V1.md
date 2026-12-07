# NETCUP_RELAY_V1 — provider amendment proposal

Status: PROPOSED_NOT_ADOPTED
Exact base: randogelist/workflows-paradise@911540d4d2909ed1a99291b609a07e242167a61a
Location: RH-Spine patch only. This document is not a provider revision.
No provider pin is changed by this patch.

## Normative addition

Replace the existing GPT.txt role line:
```
GITHUB_ACTIONS_ROLE := STATIC_VALIDATION + RECEIPT_VERIFICATION + HASH_VERIFICATION + ARTIFACT_PUBLICATION
```
with:
```
GITHUB_ACTIONS_ROLE := STATIC_VALIDATION
  + AUTHENTICATED_NETCUP_REQUEST_RELAY
  + NETCUP_DIAGNOSTIC_RETRIEVAL
  + RECEIPT_VERIFICATION + HASH_VERIFICATION + ARTIFACT_PUBLICATION
GITHUB_ACTIONS_LEAN_COMPILER := FORBIDDEN
NETCUP_COMPILER := INDEPENDENT_PERSISTENT_SERVICE
NETCUP_WORK_RELAY := MUTABLE_WORK_REQUEST + DIAGNOSTICS_ONLY
NETCUP_FINAL_RELAY := EXACT_SOURCE_FINALIZATION_REQUEST + RECEIPT_RETRIEVAL
NETCUP_PUBLICATION := AUTHENTICATE_RECEIPT + VERIFY_HASHES + PUBLISH_UNCHANGED_BUNDLE
NETCUP_WORK_RELAY != CI_CALL
NETCUP_FINAL_RELAY != CI_CALL
NETCUP_WORK_PASS != NETCUP_FINAL_PASS
NETCUP_FINAL_PASS != CI_PUBLISHED_BINARY
```

The existing CI call command continues to require a matching Netcup final
pass and to publish the original authenticated archive unchanged. Add the
same transport distinction to README.md sections 10 and 12,
INDEX-WORTHY.txt execution policy, WORKFLOW_SPECIFICATION.txt,
provider/NETCUP_BINARY_PROTOCOL.md and the custom instruction snippet.
Increment provider version on adoption; preserve all mathematical goals,
branch roles, evidence statuses and closure gates.

A relay job may authenticate to a registered loopback Netcup service, stage
a bounded exact source candidate, send an allowlisted request, retrieve state
and diagnostics, and preserve a transport receipt. It must not invoke
Lean/Lake directly or through a shell/child process, build Docker images,
create proof artifacts, modify Last-Good, or emit a final-pass result.
An independent Netcup worker executes the requested compilation, outside
the runner job. The workbench, finalizer and receipt signer are separate
trust boundaries. A relay success is not a mathematical pass.

Manual release activation requires an adopted exact provider commit,
explicit downstream Sync Workflow, and reviewed transport configuration.
The pinned provider still enumerates publication/static roles only, so
the proposed relay workflow remains dormant pending that adoption.

No root password, SSH key, bearer token, signing key or GitHub App credential
may be recorded in Git. The mailbox is optional and never a prerequisite
for a relay health check.
