# Tasks

## 1. Shared setup

- [x] 1.1 Own `scripts/devbase_hooks.py` and `tests/test_runtime_hooks.py`.
  No dependencies. Reproduce the alias, reject all four inputs on either side
  in disposable worktrees and verify unchanged wrappers and regular migration.
- [x] 1.2 After 1.1 own `skills/devbase/SKILL.md`, `tests/test_devbase_skill.py`,
  `docs/{en,ru}/` and `changelog/`. Test the rehearsal order, check Markdown
  and document actual cache effects, WIP and stock template boundaries.

## 2. Integration

- [x] 2.1 After 1.2 and the verbose diagnostics handoff, serialize shared edits,
  sync `.devbase/manifest.json`, run the combined gates and OpenSpec validation,
  update both baselines, verify both changes and pin the tested revision locally.

## Advisory verification

At `5ffb4da`, 3/3 tasks, 2/2 requirements and 3/3 scenarios covered.
`scripts/devbase_hooks.py:184-214` checks both sides before installation.
`tests/test_runtime_hooks.py:184-280` covers all 24 refusals and stock migration.
`skills/devbase/SKILL.md:75-126` and `tests/test_devbase_skill.py:126-158`
put independent results before pin promotion. The implementation follows the design.
Repeat sync and pinned CI sync both returned `No changes` in the independent checkout test.
No critical findings, warnings, suggestions or skipped checks.
