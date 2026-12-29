# Tasks

## 1. Inventory and evidence

- [x] 1.1 Start in `packs/licenses/license_policy.py` and `tests/test_pack_license.py`. Attribute npm
  findings per lock. Run offline npm tests for identical and missing targets, workspace links, development,
  optional, denied and unknown entries.
- [x] 1.2 After 1.1, reuse those paths and `tests/fixtures/` for verified Python grants. Run pack tests
  covering both sources, changed bytes, ambiguous classifiers, malformed evidence and preserved denials.
- [x] 1.3 After 1.2, update `packs/licenses/license-policy.toml` and `tests/test_pack_license.py` for
  exact BlueOak-1.0.0 acceptance. Test other versions, denied conjunctions and all 32 reported denials.

## 2. Adoption and verification

- [x] 2.1 After 1.3 and concurrent runtime work, update `packs/licenses/README.md`, `AGENTS.md`,
  `docs/{en,ru}/reference/` and `changelog/`
  for owner attribution and evidence limits. Refresh `.devbase/manifest.json` via sync and verify no drift.
- [x] 2.2 After review, serialize final gates and record commands, durations and results in both baseline
  pages. Run the unit suite, `task fast`, `task pre-push`, `task full` and `openspec validate --all`.
  Record advisory verification in this change after baseline updates.
