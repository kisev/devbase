# Spec Delta

## ADDED Requirements

### Requirement: Prepare declared pytest environments before offline tiers

CI for DevBase and generated Python starters MUST prepare pytest and pytest-xdist
from the committed uv lock before running checks that need these dependencies. Preparation
MUST keep tracked inputs intact. Existing verification of trusted inputs, workflow
permissions, pinned actions and gate coverage MUST remain in effect.

#### Scenario: Clean CI runner

- **WHEN** a fresh runner prepares either project for pre-push or full
- **THEN** the locked development dependencies are available before offline execution
- **AND** tests run without package downloads or global pytest, and no lockfile is rewritten

#### Scenario: Independent fast job

- **WHEN** fast runs on a separate clean runner for either project without global pytest
- **THEN** ty resolves test imports offline from prepared dependencies without excluding tests
- **AND** fast does not execute the test suite or depend on a previous job's environment

#### Scenario: Missing or stale test environment

- **WHEN** preparation fails or the lock does not match the project
- **THEN** the affected job fails visibly without skipping tests or silently updating the lock

#### Scenario: Unrelated project

- **WHEN** another project uses shared CI without adopting this test setup
- **THEN** CI does not install pytest or xdist on its behalf or require a uv project
