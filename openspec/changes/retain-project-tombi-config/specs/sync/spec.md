# Spec Delta

## ADDED Requirements

### Requirement: Explicit project ownership of Tombi configuration

With `docs.tombi` selected, `overrides.project_owned_configs = ["tombi.toml"]` MUST preserve the existing root
file and omit it from managed outputs while retaining both required checks, offline jobs and synced base revision
provenance. Omitted or empty selection MUST retain managed defaults.

#### Scenario: Adopt with project rules

- **WHEN** a project opts in and syncs twice at the same revision
- **THEN** the second sync reports no changes, Tombi uses project rules for offline lint and format checks, and
  missing required gate mappings still fail validation

#### Scenario: Transfer ownership

- **WHEN** explicit sync releases a previously managed file, including one edited locally
- **THEN** only its manifest entry is dropped, the file survives even with overwrite resolution, and subsequent
  project edits cause no drift while other managed edits still trigger drift and conflicts

#### Scenario: Guard the transition

- **WHEN** ownership changes before explicit sync
- **THEN** check and pinned sync fail without writes, dry-run preserves all bytes, and reverting to management
  conflicts by default with a different project file

#### Scenario: Reject unsupported ownership

- **WHEN** the list names another destination, `docs.tombi` is unselected, or the opted-in file is missing,
  a directory or a symlink
- **THEN** sync and check, including floating checks, fail without writes
