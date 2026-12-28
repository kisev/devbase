# Tasks

## 1. Native Lefthook ref cache encoding in hooks

- [x] 1.1 Add the native ref-key helper and use it in `scripts/devbase_hooks.py` so `_remote_target` maps `test-ref` to
  `devbase-test--ref`, preserves `main`, `0.2.0` and full 40/64-character SHAs, keeps doubled-hyphen/dot/underscore
  behavior native, and rejects unsupported ref forms before shared writes while preserving all existing sibling,
  foreign-file, symlink, checkout and lock protections. Owned path: `scripts/devbase_hooks.py`. No dependencies.
  Contract: shared remote cache key is `info/lefthook-remotes/devbase-<ref with '-' doubled>/remote/lefthook.yml`; no
  loader or sibling file changes. Serialization point: hooks owner only; do not touch `remote/taskfile.yml`,
  `scripts/devbase.py` or sibling tests. Acceptance: isolated runtime-hook tests for the key matrix and invalid-form
  refusal pass.
- [x] 1.2 Add isolated regression coverage in `tests/test_runtime_hooks.py` for the native cache-key matrix (`main`,
  `0.2.0`, `test-ref`, dotted/underscored/repeated-hyphen refs and full SHAs), unsupported-ref refusal before any
  shared write, and a real disposable `test-ref` setup using local upstream with native `lefthook dump`,
  `dev:hook-check` and `dev:staged`, plus a decoy at the legacy wrong path proving it is ignored and unchanged. Owned
  path: `tests/test_runtime_hooks.py`. Depends on 1.1. Acceptance: targeted isolated runtime-hook tests pass with
  private HOME/XDG/TMP, no external network, no real checkout hooks and no sibling-owned files.

## 2. Integration work

- [x] 2.1 Update shared English/Russian documentation, skill guidance and `Unreleased` changelog for the native
  Lefthook ref cache key, hyphenated refs and unsupported-form refusal. Owned paths: `docs/`, `skills/devbase/`,
  `changelog/`. Depends on tasks 1.1-1.2. Acceptance: `tests.test_docs_examples` and `tests.test_devbase_skill` pass
  and formatting checks cover changed Markdown.
- [x] 2.2 Refresh managed provenance through standard local sync, require a second `No changes`, run
  `mise exec -- task fast`, `openspec validate --all`, status, diff check and resource inspection, and keep the root
  Taskfile checksum unchanged. Owned paths: `.devbase/manifest.json`, shared verification state. Depends on 2.1.
  Serialization: integration owner only after both parallel changes stop writing. Acceptance: clean sync no-op, fast
  and OpenSpec validation pass, and no root checksum or neighbor code changes.

## Integration closeout (not tracked)

- Serial pre-push/full gates passed (557 tests each, 0 skipped), advisory verification is recorded in
  `verification.md`, and the reviewed local commit is performed after final docs, validation, sync and diff checks.
  Archive remains a separate explicit operator action.
