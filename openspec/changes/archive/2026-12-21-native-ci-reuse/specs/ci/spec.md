# Spec Delta

## ADDED Requirements

### Requirement: Native workflow reuse preserves caller and setup identity

GitHub.com consumers MUST be able to invoke all five workflows by `main`, immutable `major.minor.patch`, moving
`major.minor` or full SHA without selecting `ci.github`. Published workflows MUST check out the caller and resolve
`$/.github/actions/devbase-setup` at the called workflow commit. Setup MUST pass the verified synced
`base_source.commit` checkout to subsequent remote tasks through `DEVBASE_SOURCE`.

#### Scenario: Remote consumer excludes workflow copies

- **WHEN** a caller excludes `ci.github` and selects both CI linters
- **THEN** sync preserves the caller, installs none of the six CI files and keeps both mandatory checks
- **AND** setup checks the manifest revision with pinned check and no-op sync even when the workflow ref advances

#### Scenario: Local compatibility and lint coverage

- **WHEN** a consumer selects `ci.github` with existing defaults
- **THEN** all six files render with local `./` setup references and the existing zizmor explanation
- **AND** DevBase fast runs both workflow checks with only the exact unsupported published setup diagnostic excepted

### Requirement: Verification jobs respect effective security selection

Security MUST require both effective security components and their generated tasks. Full MUST provision the
Trivy database before the complete gate when `security.vulnerabilities` is selected, preserving offline scans,
license checks, drift checks and measurements.

#### Scenario: A remote task exists for an excluded component

- **WHEN** a security task is available but its component is excluded
- **THEN** security fails before provisioning even if both task names exist

#### Scenario: Full runs on a separate runner

- **WHEN** full executes with the vulnerability component selected
- **THEN** it provisions its own database before offline checks and fails on provisioning failure
- **AND** projects without the component run the complete gate without a Trivy download
