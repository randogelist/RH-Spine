# FD-FC-PGRH-WORK-0001 authorized release

Provider main 907982e75e97f285a5461cba0ed2511122698be6; synchronized project revision 9157e5ed0146b2fde57c61c5d6c4813791cef047.
The mathematical source base and staged source hashes are unchanged.
The user explicitly authorized this fixed work request.

Separate one-time host-management provisioning installs exact release files
and a narrow registration in the existing unprivileged crontab. It preserves
the existing gateway. The provisioning job does not execute the manager,
launch a compiler service process, submit a request, or invoke Lean/Lake.
The independent OS cron manager starts the service idle; it never submits
work. The worker validates real cron ancestry at startup. An authenticated
relay will verify the host launch receipt before submitting the exact
authorized request.

The service is a same-UID work lane, not an independent signing authority.
There is no automatic proof compilation on release staging or source edits,
no arbitrary command input, and no finalization/publication permission.
