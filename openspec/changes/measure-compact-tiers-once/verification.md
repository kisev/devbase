# Verification: measure-compact-tiers-once

## Integrated review on 2026-12-22

| Dimension | Evidence |
| --- | --- |
| Completeness | 3/3 tasks and 2/2 added requirements on `8b3f5cf` |
| Correctness | All four scenarios traced to implementation and checks below |
| Coherence | Validated compact provenance, independent arrays, existing CLI and gate contracts |

`scripts/devbase.py:1535-1549,1641-1712` preserves declaration type and checks the mapping
before dispatch. `tests/test_compact_gates.py:164-271` confirms separate offline commands,
ordered prefixes, equal boundaries, first failure propagation and repeated explicit entries.
The unchanged runner at `scripts/devbase.py:1992-2003` stopped at task seven in the real fixture.
For the review scenario, manually checked `skills/devbase/SKILL.md:65-73` against both skill pages
and reused the [serial integration results](../../../docs/en/reference/baseline.md).
Both pre-push and full passed 450 tests each. OpenSpec validated 30 items.
License, hook, CI and project task definitions were unchanged. No critical issues, warnings
or suggestions. The pre-existing Tombi archive ordering notice concerns a separate delta.

## Isolated export of `0407fe2` on 2026-12-22

- Completeness: both tasks and both requirements covered. See the [warm comparison](../../../docs/en/reference/baseline.md).
- Correctness: `load_gates_file` marks compact expansion only. `cmd_measure` validates first,
  snapshots elapsed times and retains the first failure. `tests/test_compact_gates.py`
  covers real success, failures at 1/7/16, stop at 7 in `cmd_tier`, equal boundaries,
  identical explicit prefixes and repeated commands. Ten compact tests and two focused
  core measurement tests passed. The fixture executes local Task commands only.
- Coherence: skill step 6 reuses current evidence. All 13 skill tests passed. OpenSpec
  validation passed 28 items. Ruff and ty checked the two modified Python files.

No critical findings. No consumer runs or CI execution were part of this review.

The full workflow redirects JSON without parsing it. A failed measure step prevents the
normal upload. As a separate change, opt the native full runner into a fresh per-job
timing file and validate its provenance and completeness after the public full task.
Keep failures blocking and mark incomplete traces. Retain independent measurement for
explicit arrays and unverified overrides. Leave workflow generation unchanged here.
