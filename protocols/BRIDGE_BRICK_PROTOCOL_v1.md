# BRIDGE_BRICK_PROTOCOL_v1

Status: operational protocol specification  
Repository: `randogelist/RH-Spine`  
Initial project: `NSE_FEFFERMAN_B_0001`  
Initial Spine: `Spine_0001`  
Evidence promotion caused by this file: **none**

## 1. Purpose

This protocol governs the life cycle of one adjacent Lean Spine bridge:

```text
LEFT NODE  -- BRIDGE -->  RIGHT NODE
```

It separates interactive proof development from publication:

```text
Netcup proof assembly and compilation
        ↓
immutable source-matched final pass
        ↓
content-addressed binary brick and OCI image
        ↓
GitHub CI receipt/hash verification only
        ↓
GitHub artifact publication
        ↓
verified Netcup artifact mirror
        ↓
precise proof-status tag and brick-registry entry
```

The protocol does not authorize GitHub-hosted or GitHub-job Lean compilation.
It does not change a project goal and does not itself close a bridge.

## 2. Non-implications

```text
SOURCE_PREPARED              != NETCUP_WORK_PASS
NETCUP_WORK_PASS             != BRIDGE_CLOSED
BRIDGE_CLOSED_CANDIDATE      != NETCUP_FINAL_PASS
NETCUP_FINAL_PASS            != CI_RECEIPT_PASS
CI_RECEIPT_PASS              != MIRRORED
MIRRORED                     != SPINE_FROZEN
FROZEN_BRIDGES               != SEALED_SPINE
UNCONDITIONAL_LEAN_PROOF     != PREMISE_FREE_STATEMENT
COMPILED_HYPOTHESIS_ENDPOINT != PROOF_OF_THE_HYPOTHESIS
```

Unknown or absent evidence never counts as a pass.

## 3. Roles

### 3.1 Netcup development service

The authorized Netcup service performs all mutable Lean work:

```text
source editing payload
compiler invocation
exact diagnostics
#check / #print / #print axioms
work-pass receipt
```

Transport may be the persistent HTTP protocol or a restricted SSH tunnel. Both
must submit to the same server-side bridge controller and therefore have the
same semantics.

### 3.2 Netcup finalizer

The finalizer performs one clean, source-matched compilation of the exact Git
commit after the bridge source has been closed. It produces the final receipt,
binary outputs, audit outputs, and immutable brick.

### 3.3 GitHub CI

GitHub CI is a verifier and publisher. It may:

```text
checkout the exact source commit
inspect an already-built OCI image
run the image's non-compiling verification entrypoint
verify hashes and receipts
copy the unchanged Netcup-produced bundle (no recompression or regeneration)
upload artifacts
download the uploaded artifact for mirror verification
write a promotion candidate receipt
```

It must not invoke:

```text
lean
lake build
lake env lean
lake update
lake exe cache get
docker build
```

### 3.4 Netcup mirror

The mirror stores the published GitHub artifact, its GitHub digest, the inner
brick digest, and a registry entry. It never overwrites an existing digest.

## 4. Branch and trigger policy

Proof-development branches have no push-triggered compilation CI.

Recommended branch form:

```text
bridge_assembler/<spine>/<layer>/<bridge-slug>
```

A release is requested only after a Netcup final pass, using an immutable
release request committed to a release/control branch or referenced by a tag:

```text
bridge-ready/<spine>/<bridge-id>/<source-commit>
```

The release request must point to an already-built brick and OCI image. CI is
not permitted to repair source or regenerate either object.

## 5. State machine

```text
DRAFT
  ↓
NETCUP_ASSEMBLING
  ↓
NETCUP_WORK_PASS
  ↓
BRIDGE_CLOSED_CANDIDATE
  ↓
NETCUP_FINAL_PASS
  ↓
BRICK_BUILT
  ↓
CI_RECEIPT_PASS
  ↓
MIRRORED
  ↓
PROOF_STATUS_TAGGED
```

Spine-wide states remain separate:

```text
all required bridge bricks registered → SPINE_FROZEN
root composition final-passed/published → SPINE_SEALED
```

### 5.1 DRAFT

Source is mutable. No evidence claim.

### 5.2 NETCUP_ASSEMBLING

Interactive or microscopic Netcup compilation is allowed. No CI jobs are
called for ordinary edits.

### 5.3 NETCUP_WORK_PASS

The current candidate compiles in the mutable Netcup workspace. It remains
repairable and is not final evidence.

### 5.4 BRIDGE_CLOSED_CANDIDATE

All of the following must be true:

1. the exact adjacent theorem elaborates;
2. no `sorry`, `admit`, placeholder theorem, or unintended project axiom is
   present;
3. the exact theorem type is fixed;
4. the theorem-level transitive axiom report is known;
5. the source is committed and the tree is clean;
6. the Lean toolchain and dependency manifest are pinned;
7. the Spine import firewall is satisfied;
8. left node, bridge theorem, right node, and audit umbrella are named.

### 5.5 NETCUP_FINAL_PASS

The finalizer compiles the exact committed source in a clean source-matched
workspace. Network access is disabled after dependency materialization. The
receipt records the exact host, toolchain, source commit, source tree hash,
dependency manifest hash, compiler log hash, theorem-type hash, axiom-report
hash, and import-closure hash.

### 5.6 BRICK_BUILT

The finalizer creates an immutable content-addressed binary brick and an
immutable OCI image. A repaired bridge creates a new digest; no brick is
modified in place.

### 5.7 CI_RECEIPT_PASS

CI verifies the source, brick, image, final receipt, and all hashes without
compiling Lean. It publishes the brick artifact.

### 5.8 MIRRORED

A second CI phase downloads the just-published artifact, verifies its inner
brick digest, and stores it under the Netcup mirror root with the GitHub
artifact ID and digest.

### 5.9 PROOF_STATUS_TAGGED

Only after mirror verification may the exact source commit receive the
applicable annotated tag and registry record.

## 6. Netcup workspace layout

Mutable bridge development:

```text
/home/ghrunner/netcup-spines/work/
  <project-id>/<spine-id>/<bridge-id>/
    source/
    diagnostics/
    current-state.json
```

Immutable bricks:

```text
/home/ghrunner/netcup-lean-bricks/
  <project-id>/<spine-id>/<bridge-id>/sha256-<brick-digest>/
```

GitHub artifact mirror:

```text
/home/ghrunner/netcup-github-artifacts/
  repos/<owner>__<repo>/bridge-bricks/
    <spine-id>/<bridge-id>/
      <artifact-id>-<github-artifact-digest>/
```

Human-friendly aliases such as `Last-Good` may exist, but downstream bridges
must pin the immutable digest.

## 7. Binary brick contents

```text
source/
  left endpoint source
  bridge source
  right endpoint source
  closure/audit source
  lean-toolchain
  lake-manifest.json

lib/lean/
  left endpoint .olean/.ilean
  bridge .olean/.ilean
  right endpoint .olean/.ilean
  closure/audit .olean/.ilean

audit/
  theorem-type.txt
  theorem-print.txt
  theorem-axioms.txt
  import-closure.json
  compiler.log

receipts/
  netcup-final-receipt.json
  netcup-final-receipt.hmac

bridge-brick.json
files.sha256
```

The manifest is governed by `schemas/bridge-brick-v1.schema.json`.

## 8. Final-pass required evidence

The final pass must record:

```text
project ID
Spine ID
bridge ID
left and right node IDs
exported theorem names
source repository and exact commit
tree hash and source inventory
toolchain string
dependency/lake-manifest hash
provider/base-brick digests
Netcup host identity
all compiler command records
exact theorem type
transitive theorem axiom report
import-closure/firewall report
binary inventory and hashes
final receipt hash/signature
```

A bridge final pass is invalid if any required record is absent or unknown.

## 9. OCI image contract

The image is an immutable release carrier, not the source of truth. Recommended
layers:

```text
1. pinned Lean runtime
2. pinned dependency/provider environment
3. compiled Spine foundation/endpoints
4. compiled bridge brick
5. non-compiling verification entrypoint
```

Large provider environments should be shared by immutable base digest rather
than duplicated into each bridge image.

Required image labels:

```text
org.randogelist.project
org.randogelist.spine
org.randogelist.bridge
org.randogelist.left-node
org.randogelist.right-node
org.randogelist.source-commit
org.randogelist.lean-toolchain
org.randogelist.lake-manifest-sha256
org.randogelist.brick-sha256
org.randogelist.netcup-final-receipt-sha256
```

CI invokes only the verification entrypoint, preferably with:

```text
--network=none
--read-only
--cap-drop=ALL
```

The verification entrypoint must not invoke Lean or modify the brick.

## 10. Release request

A release request is governed by
`schemas/bridge-release-request-v1.schema.json`. It must name:

```text
exact source commit
exact brick digest and Netcup brick URI
exact OCI image digest
exact Netcup final receipt digest
expected theorem and evidence statuses
artifact publication policy
intended proof-status tag
```

`READY_FOR_CI` means all compilation has already occurred on Netcup.

## 11. CI verification contract

CI must fail closed on any mismatch. It verifies:

1. checked-out source commit equals the release request;
2. source-tree hash equals the final receipt;
3. brick manifest and `files.sha256` agree with all brick files;
4. OCI digest and required labels agree with the manifest;
5. OCI verification entrypoint passes without Lean compilation;
6. theorem-type, axiom-report, import-closure, dependency, and compiler-log
   hashes match the Netcup final receipt;
7. statement status and requested tag prefix are compatible;
8. the original Netcup bundle digest and byte length match its authenticated receipt; the Actions wrapper must not change those bytes.

CI publishes the unchanged Netcup bundle. The upload artifact
ID and GitHub digest are recorded in a CI receipt.

## 12. Artifact mirror contract

A follow-up job downloads the published artifact by exact artifact name/ID,
verifies the inner brick digest, and copies it atomically into the Netcup mirror.
The mirror record contains:

```text
GitHub workflow run ID
GitHub artifact ID
GitHub artifact digest
inner bundle SHA-256
brick SHA-256
source commit
Netcup mirror URI
mirror verification time
```

An existing digest is reused only if every recorded hash agrees.

## 13. Proof and statement status

Three fields are independent:

```text
proof_status
statement_status
evidence_status
```

Allowed proof status after successful publication:

```text
UNCONDITIONAL_LEAN_PROOF
```

This describes the proof term, not whether the theorem statement has premises.

Allowed statement statuses:

```text
PREMISE_FREE
EXPLICITLY_CONDITIONAL
CONDITIONAL_ON_EXPLICIT_CERTIFICATES
```

Evidence levels:

```text
E0_SOURCE_PREPARED
E1_STATIC_INSPECTION
E2_NETCUP_COMPILED
E3_AXIOM_AUDITED
E4_PUBLISHED
```

## 14. Nametag policy

For an exact implication with visible premises:

```text
unconditional-proof/<spine-id>/<bridge-id>/<short-brick-digest>
```

For a bridge whose statement remains conditional on explicit certificate
constructors:

```text
conditional-closed/<spine-id>/<bridge-id>/<short-brick-digest>
```

For a premise-free project theorem:

```text
unconditional/<spine-id>/<root-id>/<short-brick-digest>
```

A bare `unconditional` tag is forbidden for a theorem whose statement still has
scientific hypotheses or certificate parameters.

Under the pinned provider, `FROZEN_UNCONDITIONAL` requires the exact registered adjacent signature A_i → A_(i+1), the canonical endpoint constants, no additional unresolved premise, and matching final-pass/publication evidence. Visible source-node hypotheses in an exact implication do not disqualify that bridge. A certificate-conditional result with extra premises may be registered as a candidate but must not count as a frozen bridge or close the chain.

The tag points to the exact source commit that received the Netcup final pass.
The compiled commit is never mutated merely to add binary metadata.

## 15. Registry

Registry records are governed by
`schemas/bridge-registry-entry-v1.schema.json` and stored on a dedicated
registry/control branch, for example:

```text
binary-bricks/<spine-id>/<bridge-id>.json
```

A registry entry binds:

```text
source commit
proof-status tag
brick digest
OCI digest
Netcup final receipt
GitHub artifact
Netcup mirror URI
```

Downstream bridges consume the registry entry and immutable brick digest, not a
mutable branch head.

## 16. Spine integration

A Spine can be marked `SPINE_FROZEN` only when every required adjacent bridge
has an E4 registry entry with a matching immutable brick. A Spine can be marked
`SPINE_SEALED` only when the final root composition itself receives the same
Netcup-final, CI-publication, and Netcup-mirror evidence.

For `Spine_0001`, this protocol preserves the PDE/arithmetic import firewall and
the distinction between `[EXACT]`, `[COND]`, `[OPEN-*]`, `[ROOT]`, and `[AUDIT]`.

## 17. Example: BR000109

```text
Bottom.B2_UniformDirichlet
  -- BR000109 -->
Bottom.B3_UniformGap
```

The brick carries the two endpoint modules, the bridge theorem, and the audit
umbrella. If Lean unconditionally proves the implication but the theorem has a
visible `UniformDirichletCoreModel` premise, the status is:

```json
{
  "proof_status": "UNCONDITIONAL_LEAN_PROOF",
  "statement_status": "EXPLICITLY_CONDITIONAL",
  "evidence_status": "E4_PUBLISHED"
}
```

Its tag therefore begins with `unconditional-proof/`, not bare
`unconditional/`.

## 18. Current protocol evidence

Creation of this protocol establishes only:

```text
PROTOCOL_SOURCE_PREPARED
```

It does not compile a bridge, build an image, publish an artifact, freeze a
branch, or seal a Spine.

## 19. Provider compatibility and activation gate

The exact authority is `randogelist/workflows-paradise@911540d4d2909ed1a99291b609a07e242167a61a` for the NSE-B observer. `SPINAL_COMPOSABLE_BINARY_V1` remains the canonical publication envelope: `receipt.json`, `receipt.hmac`, and `bundle.tar.gz`. A thin OCI image is an additional carrier, not a substitute for the authenticated archive. Keep the final receipt external to the archive it authenticates to avoid a circular digest. The existing dormant release YAML is blocked pending authenticated-envelope integration, exact-source checkout separation, OCI validation, and mirror verification. Do not activate or tag from it. See `protocols/DIRECT_NETCUP_WORK_LANE_v1.md` and the static envelope verifier.
