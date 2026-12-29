# Spec Delta

## MODIFIED Requirements

### Requirement: Hooks do not depend on the network

After explicit installation, selected local hooks MUST run with the pinned tools through prek
and the project’s root `.pre-commit-config.yaml`. Hook execution MUST NOT acquire DevBase or
require a DevBase hook cache. Only explicit setup, update and CI provisioning MAY fetch
the source. The engine MUST use supplied local inputs offline.

#### Scenario: Commit works offline

- **WHEN** a prepared project stages an invalid Python file and commits with no network
- **THEN** the selected Ruff job rejects the commit and the developer can correct the file
- **AND** a missing required binary fails the job without a network repair

#### Scenario: CI setup resolves base_source before invoking engine

- **WHEN** CI needs the pinned base
- **THEN** setup verifies public HTTPS and exact commit and supplies the checkout to check and sync
