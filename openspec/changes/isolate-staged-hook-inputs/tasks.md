# Tasks

## 1. Active index

- [x] 1.1 Own `scripts/devbase_hooks.py` and `tests/test_{runtime_hooks,tombi_uv}.py`.
  No dependencies. Guard destinations and isolate partial reads at both launchers.
  Run disposable offline installed-hook tests for both directions, recovery, worktrees,
  alternate indexes, deletion, rename, empty preflight, project jobs and stage fixing.
- [x] 1.2 After 1.1 own `docs/{en,ru}/`, `skills/devbase/`, `AGENTS.md` and `changelog/`.
  Explain the staged contract and unchanged tree semantics. Measure ordinary and split
  paths, check both locales and report readiness before integration.

## 2. Serialized integration

- [ ] 2.1 After 1.2 and handoff, integrate the reviewed migration and skill patch,
  sequencing shared files under one owner. Verify both changes, sync `.devbase/manifest.json`,
  run one serial gate cycle and OpenSpec validation, update baseline and record Verify.
  Commit locally with hooks and verify the resulting revision pin.
