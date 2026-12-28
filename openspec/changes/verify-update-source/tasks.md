# Tasks

- [x] Update `remote/taskfile.yml` and `scripts/devbase.py` for reviewed include checksum validation, exact target
  fetch and verification before candidate launch, explicit sync target, raw SHA/Lefthook agreement and old-loader
  refusal. Owned paths: `remote/taskfile.yml`, `scripts/devbase.py`. Verification: targeted engine/runtime tests and
  synthetic marker checks.

- [x] Update bootstrap renderer and Taskfile templates to render one anchor include checksum from source bytes.
  Owned paths: `scripts/bootstrap.py`, `templates/bootstrap/**/taskfile.yml.tmpl`. Verification: bootstrap contract
  and render tests.

- [x] Add synthetic remote/runtime tests for E63–E65, R7–R9, checksum/Lefthook mismatches, main/tag movement,
  temporary local input, exact setup restore and old-loader refusal. Owned paths: `tests/test_remote_includes.py`,
  `tests/test_runtime.py`, `tests/test_isolated_runtime.py`, `tests/test_bootstrap_*.py` as affected. Verification:
  targeted unittest commands.

- [x] Update README, EN/RU update/CLI/reference docs, skill references and changelog with target/checksum migration
  and distinctions between apply, check and pinned CI sync. Owned paths: `README.md`, `docs/en/**`, `docs/ru/**`,
  `skills/devbase/**`, `changelog/en.md`, `changelog/ru.md`. Verification: docs tests and `openspec validate --all`.

- [x] Run OpenSpec validation, local sync, targeted tests and fast gate; do not change the real root taskfile
  checksum without separate review. Owned paths: `.devbase/manifest.json` via local sync only. Verification:
  `openspec validate --all`, local sync, targeted tests and `task fast`.

- [x] Address independent review regressions: explicit exact target for fresh preview/setup, native ROOT_TASKFILE
  strict root validation, old-CLI-compatible manifest restore with marker/control proof, single-record Lefthook
  validation, affected fixture/example updates. Verification: targeted remote/runtime/bootstrap tests, sync, fast,
  validate.

- [x] Bind native checksum, `taskfile` and `flatten: true` of the direct `includes.devbase` to native
  `.TASKFILE` (including canonical `DEVBASE_TASKFILE` substitution), reject ambiguous neighbor includes before
  candidate launch, preserve distinct project includes and document the trusted-root boundary. Verification: targeted
  remote tests with two sources, positive control/neighbor, marker and zero writes.
