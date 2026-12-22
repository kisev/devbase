# Spec Delta

## MODIFIED Requirements

### Requirement: Tombi respects native per-check overrides

Selected `docs.tombi` MUST retain both offline lint and format checks in fast and full. Tree and staged
checks MUST honor native `[[overrides]]` and `[files]` exclusions in project-owned `tombi.toml`.
Local and remote consumers MUST check each matching root and nested staged file once with either matcher.

#### Scenario: Preserve vendored formatting

- **WHEN** formatting is disabled for `vendor/**/pyproject.toml` and a matching file violates lint
- **THEN** lint fails and format passes in both scopes without writes

#### Scenario: Reverse the selection and mix files

- **WHEN** a root file disables only lint and a commonly excluded file is staged with it
- **THEN** the root file still fails formatting and the excluded path fails neither check

#### Scenario: Remote advances before resync

- **WHEN** the remote advances after setup with `doublestar` enabled
- **THEN** the locked jobs handle nested paths with spaces offline and only valid deselection skips them

## REMOVED Requirements

### Requirement: Floating shell hooks support the previous synced engine

**Reason**: The engine and hooks share verified runtime inputs at one locked revision.
**Migration**: Replace legacy entrypoints and explicitly sync the pilot before setup. Both matchers,
indexed shfmt, tracked working-copy selection and exclusions remain required.
