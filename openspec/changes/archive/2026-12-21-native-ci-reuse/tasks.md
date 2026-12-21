# Tasks

## 1. Native setup and security

- [x] 1.1 After `remote-includes` defines `DEVBASE_SOURCE`, the integration owner supplies a closed setup reference
  in `scripts/devbase.py` with publication enabled in `.devbase/config.toml`. Verify default and publication rendering
  in isolation before syncing. Serialize all engine changes with the remote include work.
- [x] 1.2 After 1.1 the CI owner updates `stacks/ci/files/**`, `.github/actionlint.yaml`, `taskfile.yml` and
  `tests/test_ci*.py` for native and local setup, security selection and full. Run CI unit tests and real offline
  actionlint/zizmor fixtures for both modes, including an invalid action.
- [x] 1.3 After 1.2 the CI owner updates `stacks/ci/README.md` and `docs/{en,ru}/{how-to/configure-ci,reference/ci}.md`.
  Verify matching examples, Markdown checks and native caller syntax.

## 2. Integration

- [x] 2.1 After 1.3 the integration owner syncs managed files once, aligns `AGENTS.md`, skill guidance, changelogs
  and localized baselines, then verifies `task fast`, `task pre-push`, `task full`, `openspec validate --all`
  and advisory verification. Keep generated outputs under one owner throughout.

## Focused evidence

`mise exec -- python3 -m unittest tests.test_ci_workflows tests.test_ci_contracts` passed 48 tests in 15.675 s.
Real actionlint 1.7.12 and zizmor 1.33.1 checked both rendered modes and the bilingual SHA caller in temporary
repositories. Actionlint rejected the same reference outside the five paths and a different action within them.
The CI documentation parity test, Markdown checks, Ruff and ty passed. No hosted Actions run was performed.

`mise exec -- python3 scripts/devbase.py sync --project .` upgraded the previous engine and rendered all
six CI outputs. `mise exec -- task dev:sync` reported `No changes`. `mise exec -- task fast` (13392 ms),
`mise exec -- task pre-push` (176283 ms), `mise exec -- task full` (177132 ms) and `openspec validate --all`
(16/16) exited 0. Full ran 360 tests in 162.293 s, including the updated placeholder contract.

## Advisory verification after integration

| Dimension | Result |
| --- | --- |
| Completeness | 4/4 tasks, 2/2 added requirements |
| Correctness | Four scenarios covered by offline tests and rendered workflows |
| Coherence | Closed setup references, pinned checkout and per-job cache preparation match design |

`scripts/devbase.py:834` and `tests/test_ci_workflows.py:471` cover both setup paths.
`tests/test_ci_contracts.py:741` checks caller preservation. `tests/test_ci_workflows.py:1269`,
`:1351`, `:1391` and `:1734` cover pinned checks, component selection, provisioning and native caller lint.
No critical issues, warnings or suggestions. Ready for archive. No archive authorized.
