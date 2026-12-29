# Tasks

## 1. Project configuration

- [x] 1.1 Own `scripts/devbase.py` and `tests/test_project_tombi.py` with no dependencies. Implement the
  opt-in and test real sync, handoff, invalid settings, pinned and floating checks, managed drift, gate mappings
  and offline Tombi tasks and jobs. Run focused tests before refreshing generated files.
- [x] 1.2 After 1.1, own `docs/{en,ru}/reference/{stacks,baseline}.md`, `changelog/{en,ru}.md`, `AGENTS.md`,
  `.devbase/` generated outputs and this task record. Document adoption, rollback and scope. Serialize sync and
  Task runs. Verify no-op sync, unit tests, `task fast`, `task pre-push`, `task full` and `openspec validate --all`.
  Record baseline evidence and run advisory verification after completion.

## Advisory verification

2026-12-22: 2/2 tasks complete, 1/1 added requirement implemented, 4/4 scenarios covered.
`scripts/devbase.py` validates ownership, omits the template and releases the previous destination.
`tests/test_project_tombi.py` exercises adoption, transfer, rollback and rejected inputs with real tools.
The design and existing sync conventions are preserved. No critical findings, warnings or suggestions.
See [baseline](../../../docs/en/reference/baseline.md) for timings.
