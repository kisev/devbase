# Spec Delta

## MODIFIED Requirements

### Requirement: License placeholders and components stay thin

Core MUST support generic `@@CONFIG:<dotted.path>@@` placeholders without license schema logic.
`core.license` and `core.license-policy` MUST point to pack inputs in the existing repository. The
standalone CLI MUST run from verified runtime inputs with `licenses --project .`.

#### Scenario: Generic config placeholders render LICENSE

- **WHEN** the template references the configured copyright holder and year
- **THEN** generic rendering resolves those fields without `license.spdx` validation

#### Scenario: Thin component descriptors point to pack files

- **WHEN** both license components are selected
- **THEN** sync renders `LICENSE` and includes the pack CLI and policy in runtime verification
- **AND** core neither imports the pack nor copies it into the project

### Requirement: License check runs only in pre-push and full without a hook

`stacks/core/checks.toml` MUST declare `core.license-policy` as `dev:check-core-license-policy`
only in pre-push and full. There MUST be no staged license snippet or `core.license` check.

#### Scenario: Selected component generates a pre-push/full check

- **WHEN** a project syncs with license policy selected
- **THEN** its mapped check runs the verified pack with `licenses --project .` in pre-push and full only

### Requirement: License check stays required in full without a hook job

Gate validation MUST reject missing mappings or missing full membership for selected policy.
Exclusion removes its task and requirement. CI MAY invoke the same check. No license scan SHALL run in hooks.

#### Scenario: No license hook job exists

- **WHEN** policy is selected
- **THEN** neither the resolved jobs nor their templates scan licenses or staged manifests for licenses

#### Scenario: Gate validation preserves the license check in full

- **WHEN** a selected policy mapping or its full entry is absent
- **THEN** validation fails naming `core.license-policy` until corrected or explicitly excluded
