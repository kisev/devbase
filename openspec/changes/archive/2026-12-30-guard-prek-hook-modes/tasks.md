# Tasks

One implementation owner. Serialize writes to the runtime, reviewed fingerprint and checklist.
Use private disposable repositories, bare remotes, hooks and caches. Keep live Git configuration,
installed hooks and consuming projects untouched.

## 1. Protect all installed Git events

- [x] 1.1 Own `scripts/devbase.py`, `remote/taskfile.yml`, `tests/test_runtime_hooks.py`,
  the English and Russian CLI and update guides, `skills/devbase/references/foundation.md`
  and both changelogs. Extend the existing 0.4.2 POSIX check to all installed events without
  changing job selection or reading stdin. Review the engine and refresh the runtime fingerprint.
  Replace the old assertion that risky pre-push edits must proceed. Cover all ten hook types
  with valid arguments and input. Test unsafe refusal before prek, unchanged modes, bytes and
  staged entries, and safe execution with original arguments and input. Include a real update
  to an existing branch on a named local bare remote, a failed job and retry, an empty commit,
  mixed pushes, a branch at a published commit, deletion and no updates. Check invocation counts
  and remote refs. Document activation, native skips, release checks, recovery and post-event
  limits. Run the runtime hook, offline project, docs example and DevBase skill test modules.

## 2. Verify integration

- [x] 2.1 After 1.1, own only this checklist and the execution report. Rehearse initial setup
  and refresh from 0.4.2 in ordinary and private linked checkouts. Verify the mode regression
  with Git 2.53.0 and a client supporting worktree registration. Confirm that safe pushes
  see the expected ref and run the intended project checks on a fixed candidate.
  Run strict OpenSpec validation for the change and all items, verify against both deltas,
  obtain independent review and run `task full` on final inputs. Record commands, durations,
  outcomes, skips and findings. Recheck after fixes.

## Workflow follow-up

- Keep specification sync, archive, commit, release and activation in consumer worktrees
  subject to separate owner approval.
