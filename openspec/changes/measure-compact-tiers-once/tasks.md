# Tasks

## 1. Measurement

- [x] 1.1 After design, own `scripts/devbase.py`, `tests/test_compact_gates.py`, localized
  CLI and measurement pages and changelogs. Add timing mode and failure metadata. Serialize
  real Task fixtures and verify counts, boundaries, failures and explicit order with unittest.

## 2. Evidence

- [x] 2.1 After 1.1, own `skills/devbase/SKILL.md`, both skill and baseline pages and this
  change's verification report. Document evidence reuse. Compare identical warm fixtures
  sequentially, check skill tests, review CI compatibility and run `openspec validate --all`.
  Leave manifest sync and mandatory gates to integration.

## 3. Integration

- [x] 3.1 After 2.1, integrate on `8b3f5cf`. Preserve license and hook contracts. Own
  `.devbase/manifest.json` via sync, both baselines and this verification record. Serialize
  targeted tests, sync, fast, pre-push, full and OpenSpec validation. Verify before committing.
