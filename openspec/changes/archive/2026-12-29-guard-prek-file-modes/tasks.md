# Tasks

One implementation owner. Serialize changes to the runtime, its fingerprint and this checklist.
Use private disposable repositories for all hook installations. Leave live hooks, Git configuration
and consuming projects untouched.

## 1. Guard native installation

- [x] 1.1 Own `scripts/devbase.py`, `remote/taskfile.yml` and `tests/test_runtime_hooks.py`.
  Start from the 0.4.0 setup contract. Demonstrate the original failure in a temporary Git repository,
  then add the selective POSIX check through native prek installation. Refresh the reviewed runtime
  fingerprint after inspecting its inputs. Exercise real pre-commit and commit-msg events, including
  an unrelated tracked edit, split edits, executable files, spaces, inspection failures and a first
  commit. Cover modes 0600, 0640, 0644, 0664 and 0755 with umasks 002 and 022. Assert refusal before
  prek, actionable diagnostics, unchanged bytes, modes and staged entries, successful safe commits
  and propagation of genuine lint failures. Run the runtime hook module before marking complete.

## 2. Verify adoption and removal

- [x] 2.1 After 1.1, own `tests/test_runtime_hooks.py`, `tests/test_offline_project.py`,
  the English and Russian CLI and update guides, `skills/devbase/references/foundation.md`
  and both changelogs. Rehearse a fresh install and repeated setup over a stock 0.4.0 installation
  using the reviewed Task include. Verify alternate index handling, offline operation, unchanged
  project configuration, an unblocked pre-push with correct input and failure propagation, and
  no installation during sync, CI or hookless setup. Run the affected modules and docs and skill
  tests. Document the refusal, safe recovery, direct invocation limits, upgrade, rollback and
  native regression test required to retire the check after issue 3226 is fixed.

## 3. Integrated acceptance

- [x] 3.1 After 2.1, own only this checklist and the execution report. Run strict OpenSpec validation
  for this change and all items. Verify the implementation against all scenarios, obtain independent
  review of the final candidate and run `task full` under the repository's evidence rules. Record
  commands, timings, failures, skips and findings. Recheck affected behavior after fixes.

## Workflow follow-up

- Keep specification sync, archive, commit, release and changes to live installations subject to
  separate operator approval.
