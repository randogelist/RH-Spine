# TEST000001 deployment gate

Static validation passed on the registered Netcup host (run 45535974784).
Four Python sources parse, six embedded components match, and eight mocked
broker checks pass. No actual worker or compiler ran. The server inventory
shows all required installation components absent at inspection.

Use the reviewed v2 administrator installer; there is no need to add another
protocol layer before the one-time console provisioning. Existing private
runner cache paths are not a safe basis for unattended privileged remount
without an administrator-reviewed trust and persistence mechanism. Until
then, mount restoration is a manual administrative operation; the worker
checks every read-only dependency mount and the toolchain before compiling.

The v2 installer is still not runtime-tested. Do not treat this static pass
as installation or proof certification. Preserve the exact candidate,
provider pin and source inventory. After an actual console smoke receipt,
check server state, adopt/sync the approved provider revision, and authorize
only the exact fixed request. No local or GitHub-job Lean fallback.
