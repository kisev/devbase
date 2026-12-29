# Spec Delta

## MODIFIED Requirements

### Requirement: Profiles define executable check contracts

Each profile MUST declare required executable checks and tiers. Every selected check MUST map to a task
in `full`. Runtime dispatch MUST resolve only selected check names and propagate blocking failures. `core.license`
is artifact-only. `core.license-policy` MUST run the verified report only in pre-push and full.
On supporting revisions after 0.3.0 that task MUST report findings without a license veto.

#### Scenario: Python profile includes its declared checks

- **WHEN** Python declares lint, format and type checks
- **THEN** the mapping invokes each check in full

#### Scenario: Rust profile cannot omit clippy

- **WHEN** Rust declares lint coverage
- **THEN** the mapping invokes clippy alongside formatting

#### Scenario: License policy check contract is pre-push/full only

- **WHEN** license policy is selected
- **THEN** `dev:check-core-license-policy` runs in pre-push and full without fast or staged hooks

#### Scenario: Core license check contract declares exact command and tiers

- **WHEN** the core check contract is resolved
- **THEN** the verified pack CLI receives `licenses --project .` in pre-push and full as an advisory report
- **AND** `core.license` has no check

#### Scenario: Profile check missing from full is rejected

- **WHEN** a selected mapping or full entry is missing
- **THEN** validation fails naming the check

#### Scenario: Invalid request

- **WHEN** a caller directly requests an unknown or unselected check
- **THEN** dispatch fails without invoking a tool or treating a missing check as success
