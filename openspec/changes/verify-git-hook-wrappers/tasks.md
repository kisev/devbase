# Tasks

## 1. Git entrypoints

One owner sequences the following tasks. Shared paths: `scripts/devbase*.py`, `tests/test_runtime*.py`,
`docs/{en,ru}/`, `skills/devbase/`, `changelog/`, `AGENTS.md` and the generated `.devbase/manifest.json`.
Serialize Task loads and refresh the self-hosted manifest only through sync. Use disposable Git metadata.

- [x] 1.1 With no dependency, install, check and dispatch configured wrappers on the shared paths.
  Document the contract and verify real Git, Task and Lefthook in a clean clone, including repeat setup,
  damaged files, missing runtime, alternate index, message rejection, push input and failure, and job counts.
- [x] 1.2 After 1.1, add reviewed stock migration on the same paths. Document preview, approval and recovery.
  Verify compatible linked worktrees and refusal for custom files, links, divergent siblings and old caches
  with unchanged original hashes on conflict.

## 2. Integration

- [x] 2.1 After 1.2, record durations and results in both `docs/{en,ru}/reference/baseline.md` files
  and this change. Verify the combined contract with relevant tests, serial `task fast`, `task pre-push`,
  `task full` and `openspec validate --all`. Run advisory verification after baseline and record findings.

Serial checks passed: fast 14.552 s, pre-push 323.191 s, full 323.231 s, validation 0.821 s.
Both complete gates ran 442 tests. See the [baseline](../../../docs/en/reference/baseline.md).
