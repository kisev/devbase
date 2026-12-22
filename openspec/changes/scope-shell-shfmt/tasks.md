# Tasks

## 1. Scoped checks

- [x] 1.1 Own `scripts/devbase.py`, `stacks/shell/checks.toml`, `templates/hooks/shell.shfmt.yml`,
  `remote/lefthook.yml`, `tests/test_shell_shfmt.py`, `tests/test_templates_hooks.py` and
  synced `.devbase/` outputs. After the baseline fixture, implement tree, staged and explicit
  checks in one slice. Verify real Task and Lefthook with both matchers, legacy fallback,
  alternate index, exclusions, partial edits, no-op sync and four-space project settings.
  Serialize sync after engine and hook edits. Preserve other components and required tiers.

## 2. Adoption and verification

- [x] 2.1 After 1.1 own `docs/{en,ru}/reference/{stacks,baseline,components}.md`, `changelog/{en,ru}.md`,
  `AGENTS.md` and this change. Document tracked scope, config and migration, record measured
  proof and run `openspec validate --all`, `task fast`, `task pre-push`, `task full` and
  advisory verification in sequence. Keep generated files under the owner of 1.1.

## Advisory verification

`openspec-verify-change` reviewed the implementation on 2026-12-22 after the baseline.
The only remaining checkbox was this verification record, now complete.

| Dimension | Evidence |
| --- | --- |
| Completeness | 2/2 tasks and 3/3 added requirements |
| Correctness | All five scenarios covered by offline tests and the legacy engine probe |
| Coherence | Shared stdlib engine, original tiers, unchanged tool pins, identical synced script |

- Selection and indentation: `scripts/devbase.py:1763-1840`, `stacks/shell/checks.toml:12-18`,
  `tests/test_shell_shfmt.py:41-89`.
- Staged content and empty inputs: `templates/hooks/shell.shfmt.yml:2-4`,
  `scripts/devbase.py:1795-1840`, `tests/test_shell_shfmt.py:91-151`.
- Floating compatibility: `remote/lefthook.yml:112-127`, `tests/test_shell_shfmt.py:135-173`
  and the frozen engine check in the [baseline](../../../docs/en/reference/baseline.md).

No unresolved critical findings, warnings or suggestions.
