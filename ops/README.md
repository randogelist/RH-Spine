# Netcup verifier bootstrap

The preferred control plane is **GitHub Actions**, not persistent SSH automation.

Once the five self-hosted runner services are registered, ChatGPT can:

1. prepare or update a candidate on the corresponding RH-Spine branch;
2. push that branch through the connected GitHub tool;
3. the branch-specific workflow executes on the netcup runner;
4. inspect the resulting GitHub workflow/job status, logs, and artifacts;
5. classify the theorem as B-tier / prepared / A-tier only from that external evidence.

This keeps Lean execution external to the assistant workspace and satisfies the project's
NO_LOCAL_LEAN_EXECUTION rule.

## One-time bootstrap

On the netcup host, create a fine-grained GitHub PAT limited to
`randogelist/RH-Spine` with **Administration: read/write**. GitHub documents that
repository runner registration tokens require repository Administration write permission
and expire after one hour.

Then run:

```bash
export GITHUB_ADMIN_TOKEN='YOUR_FINE_GRAINED_PAT'
curl -fsSL https://raw.githubusercontent.com/randogelist/RH-Spine/main/ops/bootstrap-netcup-runners.sh -o /root/bootstrap-netcup-runners.sh
bash /root/bootstrap-netcup-runners.sh
unset GITHUB_ADMIN_TOKEN
```

Because RH-Spine is currently private, the raw GitHub URL may require authenticated
download. In that case clone/pull the repository with your normal GitHub credentials or
copy the script contents directly, then execute it locally on the server.

The bootstrap installs GitHub Actions runner v2.338.2 for Linux x64, verifies its
published SHA-256 digest, creates the non-root `ghrunner` service user, and registers
five repository runners with distinct labels.

Do not enable pull-request workflows on these persistent self-hosted runners. GitHub
warns that self-hosted runners can be persistently compromised by untrusted workflow
code.
