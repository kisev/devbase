# Advisory OpenSpec verification: preserve-active-hook-migration

Date: 2026-12-28. Base revision: `4d02e47`. Reviewed artifacts: `proposal.md`,
`specs/remote-includes/spec.md`, `design.md` and `tasks.md`. Apply status reports 8/8 tasks complete and
8 ADDED requirements with 16 scenarios. This verification is advisory; it does not replace tests, gates,
`openspec validate --all`, or explicit operator approval for commit/archive.

## Verification Report: preserve-active-hook-migration

### Summary

| Dimension | Status |
| --- | --- |
| Completeness | 8/8 tasks, 8 requirements with 16 scenarios |
| Correctness | 8/8 requirements covered, 16/16 scenarios covered |
| Coherence | Design followed, 0 issues |

### Requirement and scenario evidence

- Verified backups before replacement: `scripts/devbase_hooks.py:1019` copies each old file without moving the
  active path, preserves mode, flushes and verifies it; interruption coverage is in
  `tests/test_runtime_hooks.py:744`.
- Continuous per-path replacement: `scripts/devbase_hooks.py:1043` prepares and verifies a same-directory
  temporary wrapper, rechecks the old identity and uses one `os.replace`; `scripts/devbase_hooks.py:909` rejects
  links, foreign ownership and group/other write modes without changing modes. Ordinary setup without replacement
  keeps existing behavior and requirements.
- Actual filesystem verification: `scripts/devbase_hooks.py:820` reads `fstatfs` for the hooks directory;
  `scripts/devbase_hooks.py:832` allows only local ext4-family and tmpfs on Linux x86-64 and refuses unknown,
  network, overlay or unreadable types. Cases are covered at `tests/test_runtime_hooks.py:907`,
  `tests/test_runtime_hooks.py:925` and `tests/test_runtime_hooks.py:971`.
- Maintenance window: `scripts/devbase_hooks.py:877` requires `DEVBASE_HOOK_MAINTENANCE=all-git-stopped` only for
  approved replacement; EN/RU guides, CLI reference and skill document the exact command and stopped-Git condition.
- Trusted pinned stock path: `scripts/devbase_hooks.py:785` independently resolves and version-checks the trusted
  Lefthook 2.3.3 binary; `scripts/devbase_hooks.py:855` compares the candidate's two embedded paths without executing
  or resolving a path from the candidate. Custom-path refusal is covered at `tests/test_runtime_hooks.py:871`; broad
  extra-wrapper diagnosis remains in `_check_extra_known_wrappers`.
- Foreign/concurrent files: missing hooks retain no-clobber publication (`tests/test_runtime_hooks.py:1057`); target
  changes preserve foreign bytes and retain the locked state (`tests/test_runtime_hooks.py:1078`).
- Lock and retry: `scripts/devbase_hooks.py:1114` removes a lock after preflight refusal and retains it after backup
  or replacement begins, including ordinary exceptions; `tests/test_runtime_hooks.py:807` covers simulated `EIO`,
  retry refusal before owner removal and successful retry after explicit empty-lock removal.
- Limits: documentation, design and tests state one-path atomicity, no whole-set atomicity, no arbitrary
  non-cooperating writer protection, and no automatic stale-lock or whole-install recovery.

### Issues

- **CRITICAL:** none.
- **WARNING:** none.
- **SUGGESTION:** none.

Final assessment: All checks passed. Ready for archive (archive requires a separate explicit operator command).

## Evidence by kind

### Native probes on real filesystems

- On the current Linux x86-64 WSL2 stand (`6.18.58.1-microsoft-standard-WSL2`), the current focused test
  `test_replacement_uses_an_available_supported_filesystem` selected the available executable supported `/tmp` tmpfs,
  verified the actual magic unpatched and performed a real `_atomic_replace_hook` with a private `0755` file. It passed
  in the current focused and full/pre-push suites.
- Earlier on the same stand and date, before the test portability cleanup, a native focused probe exercised the real
  unpatched `_require_supported_hooks_filesystem` and `_atomic_replace_hook` separately on both available mounts:
  `/tmp` (tmpfs, `f_type 0x1021994`) and `/var/tmp` (ext4 on `/dev/sdc`, `f_type 0xef53`), including real executable
  file replacement. Both passed. That two-filesystem measurement is retained as separate host evidence, not as a
  requirement that one host expose both types or executable `/dev/shm`.
- All native stock migration tests (`test_shared_stock_migration`, interrupted migration, simulated `EIO` retry and
  target-change probe) run on a privately selected supported executable filesystem. If no such filesystem exists, only
  that unavailable native probe is skipped with a reason; deterministic refusal and algorithm checks remain mandatory.

### Six interruption points

`tests/test_runtime_hooks.py:744` launches disposable local Git repositories and injects `os._exit(79)` before and after
each of the three wrapper switches: `pre-commit`, `commit-msg` and `pre-push`. At every point each prior path exists,
is executable and contains exact old or new bytes; verified backups retain original bytes and modes. The existing
directory lock remains, repeat refuses while it exists, and after explicit owner removal the repeat completes remaining
switches while preserving backups.

### Simulations and deterministic checks

- Simulated `EIO`: `test_started_migration_exception_retains_lock_until_owner_review` injects an `OSError(errno.EIO)`
  at the second `os.replace` boundary. It is a deterministic fault injection, not a physical disk or kernel failure. It
  leaves statuses `[new, old, old]`, backups intact and the lock retained with its path and owner verification steps.
- Filesystem magic allowlist: `test_filesystem_magic_allowlist_is_deterministic` substitutes `_filesystem_magic` to
  verify every allowed magic and representative NFS, CIFS, FUSE, overlay and unknown refusals without depending on host
  mount layout. The refusal integration test also patches allowed/unsupported magic where ownership or platform behavior
  is under test.
- Filesystem selection: `test_native_migration_base_rejects_overlay_and_noexec_tmpfs` synthesizes overlay plus tmpfs
  with failing executable `X_OK` for a real private probe and confirms no candidate; adding a usable fallback confirms
  selection. This does not inspect host mount layout.
- Trusted path, mode, hardlink, platform and no-clobber tests are deterministic and mandatory; they do not require a
  successful migration or a particular host filesystem.

### Gate results on the implementation tree

- `mise exec -- task fast`: exit 0 after the final test-only portability fix.
- `mise exec -- task pre-push`: exit 0, 410 s, 523 tests passed with 0 skipped, `openspec validate --all` 42 items.
- `mise exec -- task full`: exit 0, 416 s, 523 tests passed with 0 skipped, `openspec validate --all` 42 items.
- Exact durations and command rows are recorded in `docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md`.

### Limitations and non-goals

- Supported migration replacement is limited to tested Linux x86-64 with local ext4-family or tmpfs storage and safe
  owner-only write permissions. Overlay, network, unknown or ambiguous filesystems and unsupported platforms refuse
  before replacement.
- Atomicity is per path only; a mixture of exact old and new hooks is allowed after interruption. No maintenance mode,
  transaction manager, automatic rollback, automatic stale-lock recovery or whole-set recovery (point 17) is added.
- The lock excludes cooperating DevBase setup processes only. It does not exclude arbitrary same-user writers, Git
  processes or editors that ignore it; the confirmed maintenance window and owner review cover that boundary.
- Tests use isolated disposable local Git repositories without network access. No real installed consumer hooks, Vibe,
  other consuming repositories, releases, pushes, tags or archives were changed. Power loss and physical disk errors
  were not tested; EIO and process interruption are explicit deterministic injections.
