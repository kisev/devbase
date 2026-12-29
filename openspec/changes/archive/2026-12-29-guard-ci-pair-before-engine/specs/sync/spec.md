# sync

## ADDED Requirements

### Requirement: CI direct engine invocations require a verified bound pair

When `CI` is set, direct engine operations that resolve a base source MUST require non-empty matching local
`DEVBASE_SOURCE` and `DEVBASE_TASKFILE` paths, an explicit `--devbase` resolving to that source, and no `--remote`.

#### Scenario: Missing incomplete or mismatched pair fails before source access or writes

- **WHEN** a direct `sync` runs with `CI=true` and a relative configured source after a template change, with a missing
  pair, an incomplete pair or a mismatched taskfile path
- **THEN** it fails non-zero before resolving the source or writing files and the project snapshot is unchanged

#### Scenario: Foreign pair missing devbase or remote option is refused without writes

- **WHEN** a direct `sync` runs with `CI=true` and a foreign pair, a verified pair without `--devbase`, or a verified
  pair with `--remote`
- **THEN** it fails non-zero and leaves the project snapshot unchanged

#### Scenario: Read-only generated helper commands remain callable

- **WHEN** generated checks invoke the engine's read-only `check-shfmt` or `component-enabled` helpers in CI
- **THEN** they do not require their own `--devbase` argument and do not write project files

### Requirement: CI setup is disabled and verified-pair sync stays pinned

When `CI` is set, `setup` MUST be refused before writes and sync with the verified pair MUST remain pinned: clean state
prints exactly `No changes` with no writes, including with `--resolve overwrite` or `--dry-run` applied separately,
while drift, template/fingerprint or commit mismatch or any pending change MUST fail before writes under any option.

#### Scenario: CI setup cannot modify fresh or existing projects

- **WHEN** `setup` runs with `CI=true` with or without a verified pair against a fresh or existing project
- **THEN** it fails non-zero and leaves the project snapshot unchanged

#### Scenario: Verified pair clean sync is a pinned no-op

- **WHEN** a direct or composite engine `sync` runs with the verified pair, matching `--devbase` and a clean manifest
  and working tree, with no options or with `--resolve overwrite` or `--dry-run` applied separately
- **THEN** each run exits zero with exactly `No changes` and leaves the project snapshot unchanged

#### Scenario: Drift and changed templates fail closed under pinned sync

- **WHEN** a verified-pair `sync` sees managed-file drift, a changed base template fingerprint or any pending change,
  with no options or with `--resolve overwrite` or `--dry-run`
- **THEN** it fails non-zero before writes and the project snapshot remains unchanged
