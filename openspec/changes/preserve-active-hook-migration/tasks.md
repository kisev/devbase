# Tasks

## 1. Continuous per-hook migration

- [x] 1.1 In `scripts/devbase_hooks.py`, require confirmed maintenance only for approved stock replacement, verify
  owner-controlled directories and single-link executable files, save and verify separate old-byte and old-mode
  backups before switching, publish a complete same-directory temporary wrapper and atomically replace one active
  path, preserve no-clobber initial publication and keep the existing lock. Verify with a focused `unittest` run
  covering approval confirmation, ownership/platform refusals and unchanged existing preview/setup behavior.
- [x] 1.2 In `tests/test_runtime_hooks.py`, adapt migration fixtures to the maintenance confirmation and add isolated
  local-repository regressions with `os._exit(79)` before and after each wrapper switch including `commit-msg`,
  backup integrity, lock refusal and owner-cleared retry, concurrent/foreign files, changed targets and unsupported
  platform. Verify the focused `unittest` cases through `mise exec --` with no network or real hooks affected.
- [x] 1.3 Retain `.git/devbase-setup.lock` and include its path and owner verification procedure after any failure
  following backup or replacement start, including ordinary `EIO`, while removing a new lock after preflight refusal;
  add isolated simulated-`EIO` retry evidence before and after owner lock removal with exact statuses and backups.
- [x] 1.4 Verify the actual hooks filesystem with standard-library Linux `fstatfs`, allowing only tested local
  ext4-family and tmpfs and refusing network, overlay and unknown types; reject group and other write bits on both
  hooks directory and executable target without changing modes, while accepting typical umask 022 stock setup; require
  exact stock bytes referencing the independently verified trusted pinned Lefthook 2.3.3 binary path without executing
  candidate paths, preserve custom paths and keep broad extra-wrapper diagnosis. Verify with focused tests on actual
  available tmpfs and ext4-family storage and negative cases.

## 2. Operator guidance

- [x] 2.1 Update `docs/en/how-to/update-base.md`, `docs/ru/how-to/update-base.md`, `docs/en/reference/cli.md`,
  `docs/ru/reference/cli.md`, `skills/devbase/references/foundation.md`, `changelog/en.md` and `changelog/ru.md`
  (`Unreleased`) with the maintenance window command, verified backups, lock/stale-lock procedure, per-file and
  platform limits. Verify that bilingual commands and guarantees match and that markdown checks accept the edits
  during `fast`.
- [x] 2.2 Update `skills/devbase/SKILL.md` and all affected EN/RU guides, changelog, design, spec and tasks so approval
  commands include the maintenance confirmation, lock/retry and verification conditions are accurate, no multi-file
  atomicity is promised, and gates/commit permission wording is corrected. Verify references and bilingual consistency
  in the focused checks and `fast`.

## 3. Self-hosted manifest and focused verification

- [x] 3.1 Run standard local DevBase sync to refresh `.devbase/manifest.json` for the changed runtime sources, then
  run targeted hook tests through `mise exec --`, `task fast` and `openspec validate --all`. Owned paths:
  `.devbase/manifest.json` plus generated manifest entries only; serialize this shared manifest update under this
  change owner. Verify the diff contains no consumer, staged, committed or published state.
- [x] 3.2 After review fixes, rerun the focused migration suite through `mise exec --`, refresh `.devbase/manifest.json`
  by standard local sync, run `task fast` and `openspec validate --all`, and record the exact results.

## Workflow follow-up

- Independent review precedes `pre-push`, `full`, baseline, `openspec-verify-change` and commit for this change.
  After review and requested fixes, the approved workflow can run required gates without a separate gate permission;
  commit and archive always require an explicit operator command and were not performed here.
