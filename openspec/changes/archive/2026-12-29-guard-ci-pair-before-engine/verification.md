# Verification report: guard-ci-pair-before-engine

Advisory `openspec-verify-change` review on 2026-12-28 of the implemented change against
`proposal.md`, `specs/remote-includes/spec.md`, `specs/sync/spec.md`, `design.md` and `tasks.md`.
This review is advisory and does not replace tests, gates, `openspec validate --all` or operator approval.

## Summary

| Dimension | Status |
| --- | --- |
| Completeness | 7/7 tasks complete; 3 ADDED requirements and 11 scenarios |
| Correctness | 3/3 requirements mapped; 11/11 scenarios covered |
| Coherence | Design followed; 0 issues |

## Completeness

- Tasks: 7/7 complete (`openspec instructions apply --change guard-ci-pair-before-engine --json`,
  state `all_done`).
- `remote-includes`: one ADDED requirement (`CI engine tasks require a verified local source pair`) with 5 scenarios.
- `sync`: two ADDED requirements (`CI direct engine invocations require a verified bound pair`,
  `CI setup is disabled and verified-pair sync stays pinned`) with 6 scenarios.
- No REMOVED or RENAMED requirements.

## Correctness and scenario mapping

- Task guard: `remote/taskfile.yml:358-381` validates the local `DEVBASE_SOURCE`/`DEVBASE_TASKFILE` pair and executed
  include before ref parsing, runtime access or launch. `tests/test_remote_includes.py:318` covers missing,
  incomplete and mismatched pairs plus the E71 manifest snapshot; `:389` covers verified self-hosted clean no-op,
  check, setup refusal and drift refusal; project tasks run without the engine.
- Engine guard: `scripts/devbase.py:797-834` is invoked before project/source access at `:2457`, requires matching local
  paths, rejects a foreign `--devbase`, `--remote` and `setup`, and lets only read-only `check-shfmt`/
  `component-enabled` helpers run without `--devbase`.
- Direct CLI snapshots: `tests/test_base_source.py:783` covers relative configured source after a template change with
  missing/incomplete/mismatched/foreign pairs and unchanged snapshots; `:853` covers clean pinned sync with no options
  and with `--resolve overwrite`/`--dry-run` separately (exit 0, exact `No changes`, unchanged snapshot), drift refusal
  under each option and changed-template refusal; `:893` covers setup refusal on fresh and existing projects.
- Pinned sync behavior: `scripts/devbase.py:1398,1526` retains pinned-checkout semantics and fails before writes on
  drift; composite/self-hosted paths remain covered by `tests/test_ci_workflows.py:1145,1264` and
  `tests/test_bootstrap_contract.py:772`.
- Host CI isolation: synthetic local fixture helpers clear inherited `CI`, `DEVBASE_SOURCE` and `DEVBASE_TASKFILE`;
  explicit CI tests still set the pair. Targeted tests passed under an outer `CI=true` pair.
- Documentation and delta: EN/RU docs, skill guidance, `Unreleased` changelog, design, proposal and deltas describe
  the verified pair, strict `--devbase`/no `--remote`/setup-refusal contract and pinned clean-option behavior.

## Coherence

- Design followed: the Task guard sits at the remote command entry; the engine guard sits before dispatch and project
  path checks; Task include loading, project tasks, non-CI local behavior and existing #5 checksum/digest validation are
  preserved. Root Taskfile checksum and `remote/taskfile.yml` SHA-256 were not changed by this correction.

## Issues

- CRITICAL: none.
- WARNING: none.
- SUGGESTION: none.

## Gate evidence

- Serial `mise exec -- task pre-push` and `mise exec -- task full` both exited 0 on the stable tree; each ran 557
  unittest tests with 0 skipped (`426.770 s` and `469.388 s` unittest time) and 48 OpenSpec items. See the
  [baseline](../../../docs/en/reference/baseline.md#ci-guard-and-lefthook-ref-cache-package-on-2026-12-28).
- Reviewed `remote/taskfile.yml` SHA-256:
  `81d805e653629dca47af239ddf7f9608e7150d318d7ad168bef42f70f3a807cd`.
- Standard local sync after the final tree reported `No changes`; `mise exec -- task fast`, final docs checks,
  `openspec validate --all` (48 passed, 0 failed) and `git diff --check` passed.

## Final Assessment

All checks passed. Ready for review/archive under the advisory process; archive requires a separate explicit operator
command.
