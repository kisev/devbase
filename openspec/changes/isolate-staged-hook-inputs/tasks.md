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

- [x] 2.1 After 1.2 and handoff, integrate the reviewed migration and skill patch,
  sequencing shared files under one owner. Verify both changes, sync `.devbase/manifest.json`,
  run one serial gate cycle and OpenSpec validation, update baseline and record Verify.
  Commit locally with hooks and verify the resulting revision pin.

## Advisory verification

At `9ff68e1`, 3/3 tasks, 2/2 requirements and 4/4 scenarios covered.
`scripts/devbase_hooks.py:276-396` implements destination checks and the private view.
`tests/test_runtime_hooks.py:319-477` exercises empty preflight, mixed paths, alternate
indexes, recovery, native fixing and split reads. `tests/test_tombi_uv.py:171-212`
checks the nested schema and working-tree distinction. The design matches the code.
The independent pinned CI sync reported `No changes`. See the bilingual baseline for
gate results and timing scope. No critical findings, warnings, suggestions or skipped checks.
