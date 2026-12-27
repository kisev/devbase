# Spec Delta

## ADDED Requirements

### Requirement: Selected license task stays in pre-push and full in explicit gates

When `core.license-policy` is selected, gate validation MUST require its effective mapping target and any separately
scheduled `dev:check-core-license-policy` task to run in `pre-push` and `full` and not in `fast` for compact and explicit
declarations. A project wrapper MAY stand in for the generated task and is checked separately at execution.

#### Scenario: License mapping outside pre-push and full is rejected

- **WHEN** the selected license mapping is missing from `pre-push` or `full`, or appears in `fast`
- **THEN** validation fails naming `core.license-policy`, the mapped task and tiers before any task starts

#### Scenario: Separately scheduled license task is rejected in fast

- **WHEN** `dev:check-core-license-policy` is scheduled separately in `fast` or misses `pre-push`/`full`
- **THEN** validation fails naming `core.license-policy`, the generated task and tiers

#### Scenario: License wrapper in pre-push and full is accepted

- **WHEN** `core.license-policy` maps to a project wrapper present in `pre-push` and `full` and absent from `fast`
- **THEN** validation accepts the declaration and the wrapper may invoke the generated check at execution
