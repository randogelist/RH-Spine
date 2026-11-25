# Review-ready provider amendment — 1.1.0

This is a proposal stored in RH-Spine, not a new canonical provider release.
The actual provider main remains 911540d4d2909ed1a99291b609a07e242167a61a (1.0.0).

The attached `provider-v1.1.0.patch` changes twelve provider files consistently:
version, README, GPT, index, specification, state, changelog, custom
instructions, protocol, commands, pin template and static validator.
It adds two transport roles and distinguishes the work relay, final relay
and publication channel. It preserves all existing proof evidence and
sealing rules. The provider remains documentation-only.

## Review and adoption

In an authorized checkout of workflows-paradise at the exact base above:
check the base commit and clean worktree, inspect the patch, use
`git apply --check /path/to/provider-v1.1.0.patch`, then apply on an authorized
proposal branch. Review, statically validate and merge only by an explicit
provider-owner decision. Do not use a proposal SHA as canonical provider main.
The proposal itself does not activate the relay.

After a reviewed provider revision reaches main, use the project's explicit
Sync Workflow command with that exact new commit, preserving theorem sources,
goal and evidence. Then the administrator may provision the scoped inactive
worker using the existing v2 installer, check the real isolation smoke and
authorize an exact candidate. Provider adoption alone does not grant server
access or prove that the worker is deployed.

No changes to workflows-paradise or any project pin are made by this package.
No compilation or CI publication requested. The patch was generated from
the exact pinned files and static checks; git apply and real provider
validation remain to be performed by the adopter.
