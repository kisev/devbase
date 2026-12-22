# Tasks

## 1. Shared rollout

- [x] 1.1 After `verify-git-hook-wrappers`, one owner edits `scripts/devbase_hooks.py` (setup only),
  `tests/test_runtime_hooks.py`, `skills/devbase/SKILL.md`, `tests/test_devbase_skill.py`,
  `docs/{en,ru}/{how-to/update-base,reference/skill}.md` and `changelog/{en,ru}.md` serially.
  Explain refusals without relaxing recognition. Test unknown hooks, incompatible worktrees,
  checkout conflicts and approved migration in disposable repositories. Check skill coverage,
  Markdown and strict OpenSpec. Serialize integration with other edits to the hook module.
