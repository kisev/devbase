# Spec Delta

## ADDED Requirements

### Requirement: Selected check mappings reject foreign generated tasks

A selected check in `[profile_checks]` MUST NOT map to a generated `dev:check-*` task belonging to another check.
Validation MUST reject this in compact and explicit gate forms before any task starts, accept project wrappers and the
selected check's own generated task, and report the gates file and check key.

#### Scenario: Foreign generated mapping is rejected in both forms

- **WHEN** a selected check maps to another check's generated task in compact or explicit gates and `gates`, `check`,
  `measure` or a tier runs
- **THEN** validation fails naming the gates file and check key before any child task starts

#### Scenario: Foreign generated target is not hidden by tier placement

- **WHEN** the foreign generated target appears in valid tiers such as `pre-push` and `full`
- **THEN** identity validation still rejects the mapping

#### Scenario: Foreign generated mapping outside required keeps source and key

- **WHEN** compact `[profile_checks]` maps a selected check to a foreign `dev:check-*` task absent from `required`
- **THEN** validation rejects it naming the gates file and check key without echoing the rejected value

#### Scenario: Project wrapper and own task remain valid

- **WHEN** a selected check maps to a project wrapper or its own generated task and tier placement is valid
- **THEN** validation succeeds and execution uses the mapped task

### Requirement: Strict declared tiers gate selected checks in explicit arrays

A selected check declaration with `strict_tiers = true` MUST require its effective mapping target and any separately
scheduled own generated task to run in every declared tier and no undeclared tier. Other explicit arrays MUST keep
independent tiers, order and repetition.

#### Scenario: Strict mapped task placement is enforced

- **WHEN** a strict selected check's mapped task is missing from a declared tier or appears in an undeclared tier
- **THEN** validation rejects it before execution naming the check, mapped task and tiers

#### Scenario: Separately scheduled generated task is checked

- **WHEN** the strict check's own generated task is scheduled separately in an undeclared tier or misses a declared tier
- **THEN** validation rejects it naming the check, generated task and tiers

#### Scenario: Compact placement diagnostics list every violation in stable order

- **WHEN** compact gates misplace a wrapper, own generated task, or both for a strict check
- **THEN** diagnostics include the gates file, check key, mapped or generated task name and tiers, with mapped
  violations before generated violations and both present when both fail

#### Scenario: Unrelated explicit checks keep independent tiers

- **WHEN** another selected check uses independent explicit tiers, repetition or order while the strict check is valid
- **THEN** validation accepts the declaration

#### Scenario: Excluded strict component removes the requirement

- **WHEN** the strict check's component is excluded from the effective selection
- **THEN** no strict placement requirement is produced
