# Verification report: validate-check-identity-and-license-tiers

Advisory review on 2026-12-27 after recording the
[baseline](../../../docs/en/reference/baseline.md) and the serial `pre-push` and `full` runs.

| Dimension | Result |
| --- | --- |
| Completeness | 4/4 tasks complete, 2/2 gates requirements and 1/1 licenses requirement located |
| Correctness | 3/3 added requirements and 12/12 scenarios traced to implementation and tests |
| Coherence | Generic engine validation and declarative `strict_tiers` preserve no-license-logic core and existing contracts |

- Identity validation: `scripts/devbase.py:1522-1590` (compact) and `scripts/devbase.py:1637-1748` (explicit) reject
  a selected check mapping to a foreign generated `dev:check-*` task with gates path and check key before dispatch.
  Project wrappers and the check's own generated task remain valid. `tests/test_compact_gates.py:84-176` and
  `623-693` cover both forms, foreign mapping outside `required`, wrapper/own-task acceptance and zero child starts.
- Strict tiers: `scripts/devbase.py:67,731-766` declares and loads the optional boolean `strict_tiers`; only
  `stacks/core/checks.toml` marks `core.license-policy` with it. Explicit validation checks the mapped task and a
  separately scheduled own generated task against every declared tier and absent undeclared tiers; compact reports
  every mapped and generated violation with path, key, task kind/name and tiers in stable mapped-then-generated order
  (`scripts/devbase.py:1564-1590`, `1729-1745`). Other explicit arrays stay independent.
- Default gates: `_default_gates` skips legacy fast-to-`pre-push` expansion for strict checks (`scripts/devbase.py:2096-2107`);
  `tests/test_compact_gates.py:177-226` proves strict fast/full emits no pre-push, non-strict keeps legacy behavior and
  both generated explicit files validate.
- Wrapper and migration evidence: `tests/test_compact_gates.py:694-743` executes a project wrapper that calls the
  real generated license task, then confirms a temporary `required_locks = ["uv.lock"]` config makes the real policy
  fail with `missing required locks: uv.lock` and no `WRAPPER_OK`. `tests/test_compact_gates.py:744-811` runs the
  documented target-engine `gates --project ... --devbase ...` command from another directory, proving target source
  reading, unchanged gates bytes and no wrapper execution.
- Documentation and deltas: localized `gates`, `cli`, `components` and `license-policy` references, both changelogs,
  the skill reference and the gates/licenses deltas describe the same identity, strict-tier, migration and diagnostic
  contract without changing main specs. Existing affected fixtures were updated without weakening negative tests.

All checks passed. No critical issues, warnings or suggestions remain.
