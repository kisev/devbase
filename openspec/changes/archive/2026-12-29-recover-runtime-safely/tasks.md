# Tasks

## 1. Runtime recovery implementation and regressions

- [x] 1.1 In the single-owner runtime slice, update `scripts/devbase.py` with strict error-reporting
  inventory, bounded same-key writer locking, refusal that preserves unknown/unsafe records, and
  atomic recovery that never exchanges damaged bytes back after publication; add regressions in
  `tests/test_isolated_runtime.py` and `tests/test_runtime.py`. Verify with:

  ```bash
  python3 -m unittest \
    tests.test_runtime.RuntimeTests.test_restore_exact_revision_and_reject_corruption_before_execution \
    tests.test_runtime.RuntimeTests.test_concurrent_publication -v
  python3 -m unittest tests.test_isolated_runtime -v
  ```

- [x] 1.2 Cover unreadable nested entries, root/entry/fingerprint failures, known missing files,
  unknown entries/links, pre/post `os._exit` interruption and retries, negative post-exchange
  verification, and the real remote Task guarded launch while the first writer still holds the lock;
  verify the second writer is still blocked after the reader finishes and run
  `python3 -m unittest tests.test_isolated_runtime -v`.

## 2. OpenSpec acceptance

- [x] 2.1 Validate the change with `openspec validate recover-runtime-safely --strict` and resolve
  all errors or warnings without expanding implementation paths.

## Ownership and serialization

- Task 1.1 owns `scripts/devbase.py`, `tests/test_isolated_runtime.py`, and `tests/test_runtime.py`,
  and `openspec/changes/recover-runtime-safely/tasks.md`; Task 1.2 is a dependent continuation of
  the same serialized slice and owns the same runtime/test files. No task runs concurrently against
  these shared paths.
- Task 2.1 depends on Tasks 1.1–1.2 and owns only `openspec/changes/recover-runtime-safely/`
  artifacts.
- Contract: no CLI or manifest interface change; unknown content produces refusal with its existing
  path and contents preserved. For damaged records, the cache key layout is unchanged and Linux uses
  same-filesystem atomic directory exchange; platforms without that primitive fail closed when
  replacing an existing damaged record. Integration regressions prove a known-path symlink refuses
  setup without changing the symlink target or manifest, then explicitly remove it as owner and
  verify the retry restores a regular file. Concurrent publication leaves exactly the runtime root
  and the safe per-key lock file.
- Broader `task fast`, `task pre-push`, `task full`, docs/changelog/baseline updates, and final
  integration checks remain with the integrator as requested.
