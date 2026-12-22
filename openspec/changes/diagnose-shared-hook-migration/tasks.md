# Tasks

## 1. Shared rollout

- [x] 1.1 After `verify-git-hook-wrappers`, one owner edits `scripts/devbase_hooks.py` (setup only),
  `tests/test_runtime_hooks.py`, `skills/devbase/SKILL.md`, `tests/test_devbase_skill.py`,
  `docs/{en,ru}/{how-to/update-base,reference/skill}.md` and `changelog/{en,ru}.md` serially.
  Explain refusals without relaxing recognition. Test unknown hooks, incompatible worktrees,
  checkout conflicts and approved migration in disposable repositories. Check skill coverage,
  Markdown and strict OpenSpec. Serialize integration with other edits to the hook module.

## Advisory verification

At `9ff68e1`, 1/1 task, 2/2 requirements and 3/3 scenarios covered.
`scripts/devbase_hooks.py:107-119` and `:176-251` retain strict recognition and identify
conflicts. `tests/test_runtime_hooks.py:184-246` covers both modes, linked inputs and
old checkouts. `skills/devbase/SKILL.md:75-111` and `tests/test_devbase_skill.py:124`
cover coordinated updates. The design matches the code. No critical findings, warnings,
suggestions or skipped checks.
