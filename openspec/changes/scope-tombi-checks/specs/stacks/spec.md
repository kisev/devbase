# Spec Delta

## ADDED Requirements

### Requirement: Tombi respects native per-check overrides

Selected `docs.tombi` MUST retain both offline lint and format checks in `fast` and `full`.
Tree tasks and staged jobs MUST honor native `[[overrides]]` and common `[files]` exclusions in a
project-owned `tombi.toml`. Generated and floating jobs MUST cover root and nested staged paths once each
with either Lefthook matcher, using the existing `component-enabled` interface.

#### Scenario: Preserve vendored formatting

- **WHEN** `vendor/**/pyproject.toml` disables formatting and a nested matching file has a lint violation
- **THEN** lint fails and format passes in both scopes without writing the file

#### Scenario: Reverse the selection and mix files

- **WHEN** a root file disables lint only and a commonly excluded file is staged alongside it
- **THEN** the root file still fails formatting and the excluded path fails neither check
- **AND** files without an override retain both checks

#### Scenario: Remote advances before resync

- **WHEN** a consumer synced at `05d23b606c374120df5ac5e1e4ecb772f9de8460c979b216847596a58cc7c2ec`
  uses the newer remote jobs with `doublestar`
- **THEN** nested paths containing spaces reach the selected checks offline and deselection skips them
