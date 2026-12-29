# Tasks

## 1. Scope Tombi checks

- [x] 1.1 Own `templates/hooks/docs.tombi.yml`, `remote/lefthook.yml`, `tests/test_project_tombi.py`
  and synced `.devbase/` outputs. No dependencies. Verify native lint and format exclusions in real tasks
  and both hook sources with both matchers, mixed paths and deselection. Serialize sync after hook edits.
- [x] 1.2 After 1.1 own `docs/{en,ru}/reference/{stacks,baseline}.md`, `changelog/{en,ru}.md`, `AGENTS.md`
  and this task record. Document tested native overrides and limits. Serialize `task dev:sync`, `task fast`,
  `task pre-push` and `task full`. Confirm no-op sync, tests and `openspec validate --all`. Record evidence
  and advisory verification.

## Advisory verification

2026-12-22: 2/2 tasks complete, 1/1 added requirement implemented, 3/3 scenarios covered.
`templates/hooks/docs.tombi.yml` and `remote/lefthook.yml` preserve native commands and match nested paths.
`tests/test_project_tombi.py` confirms the documented rules, both matchers and remote deselection.
Design and code patterns match. No critical findings, warnings or suggestions.
See the [baseline](../../../docs/en/reference/baseline.md) for timings.
