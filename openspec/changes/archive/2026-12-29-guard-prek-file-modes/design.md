# Design

## Context

See [the proposal](proposal.md). The reference checkout is DevBase 0.4.0 at
`144c8645a2774fc48016a722dadb72b117725a83666ab4f31a427cc7ef3bacf1`.
The native manager temporarily checks out tracked files before running jobs. In the
[upstream reproduction](https://github.com/j178/prek/issues/3226), even a no-op job
changes permissions. A separate disposable probe confirmed that the native
[`--hook-command`](https://prek.j178.dev/dev/reference/cli/#prek-install) runs before
this step on Git 2.53.0 and 2.56.1.

## Goals / Non-Goals

Keep one install command and a single, removable check at the boundary before prek.
Keep staged input handling, configuration and job dispatch entirely native. Do not manage
linked worktrees, implement a second installer, save copies, run chmod or alter global settings.

## Decisions

- Use `prek install --config .pre-commit-config.yaml --hook-command ...` during explicit
  setup on POSIX. Pass a short self-contained check using the existing Python 3 interpreter
  in isolated mode. Keep it in the reviewed engine and quote arguments for the native installer.
  No network, Task process, persistent helper file or DevBase checkout is needed at commit time.
  Preserve native installation on other platforms. Test both initial install and refresh.
- Check pre-commit and commit-msg before handing over to prek. Use the actual hook event
  before the argument separator. Preserve arguments, stdin, environment, working directory,
  active index and return status. Execute prek exactly once on success. Never fall back to
  an unguarded commit on error. Keep push events and job selection unchanged.
- Query Git once for unstaged tracked changes, with NUL-delimited paths, raw index modes,
  no rename folding, external diff, text conversion or optional index writes. Inspect current
  metadata without following symlinks. Compare ordinary regular-file permissions with the
  expected mode from the indexed executable bit (`0666` or `0777`) masked by the process
  umask. Restore the original umask immediately after reading it. Do not skip files based
  on extensions or job filters. Refuse uncertain mode predictions for affected files.
- On refusal, identify the path safely, show the mode mismatch when known and recommend
  finishing the pending edit separately or using an isolated checkout. Never suggest
  staging unrelated files, weakening permissions or skipping hooks.

A regular first job runs too late. Forcing a narrower umask also changes legitimate permissions.
Rejecting every dirty tree would break ordinary partial commits. Downgrading reproduced the
problem on older releases. Post-run repair cannot prevent transient exposure or handle interruption.

## Risks / Trade-offs

- A valid commit can be blocked by unrelated edits → document this deliberate refusal and recovery.
- Platform differences → target ordinary POSIX file modes. Document limits around ACLs, unusual
  filesystems, filters, concurrent writes and changes made by jobs themselves. This check is
  not a general filesystem isolation or crash recovery mechanism.
- An existing installation can bypass the new command → require explicit setup and test real
  Git events in a disposable checkout. A successful configuration parse alone proves nothing
  about activation. Keep shared hooks and previous managers under project-owner control.

## Migration Plan

Pin the reviewed release and include digest, then repeat setup in a prepared checkout.
Rehearse with the target project's jobs first. Keep the existing restrictions on incompatible
worktrees. Direct `prek run` is outside the installed Git hook path.

To roll back, restore the previous reviewed pin and native setup only after assessing the
original exposure. Keep affected commits on hold if the previous revision is unsafe.
When an upstream release fixes issue 3226, rerun the mode regression cases against native
prek alone. After proof and approval, remove the temporary command, update the pin and
repeat setup. Keep regression coverage for unchanged permissions.
