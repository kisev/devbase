# Tasks

One implementation owner. Serialize writes to the runtime, fingerprint and checklist.
Use disposable repositories with isolated Git settings and caches. No changes to live hooks
or consuming projects.

## 1. Install private hooks through native prek

- [x] 1.1 Own `scripts/devbase.py`, `remote/taskfile.yml`, `tests/test_runtime_hooks.py`,
  the English and Russian CLI and update guides, `skills/devbase/references/foundation.md`
  and both changelogs. Start from the 0.4.1 setup contract. Detect the prepared private
  destination and pass the current worktree's Git directory to the existing native installer.
  Preserve normal setup elsewhere, the mode check and project event selection. Refresh the
  reviewed fingerprint. Test first and repeat setup with a linked checkout, spaces in paths,
  unchanged main hooks and configuration, unsupported or conflicting targets, shared settings
  and a redirected hooks directory. Document owner preparation, actual hook verification and
  rollback. Run the runtime hook, offline project, docs example and DevBase skill test modules.

## 2. Verify integration

- [x] 2.1 After 1.1, own only this checklist and the execution report. Exercise the reviewed
  Task include with Git 2.53.0 and a Git supporting worktree registration in disposable clones.
  Verify installation by the newer client followed by use with the older one. Check actual
  Git events, partial staging, refusal before a risky mode change, message rejection, push
  input and failure propagation to a local bare remote. Confirm one invocation per applicable
  event, main behavior and no shared hook changes. Run strict OpenSpec validation for the
  change and all items, implementation verification, independent review and `task full`
  on final inputs. Record commands, durations, skips and findings. Recheck after fixes.

## Workflow follow-up

- Keep specification sync, archive, commit, release and activation in consumer worktrees
  subject to separate owner approval.
