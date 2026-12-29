# Spec Delta

## ADDED Requirements

### Requirement: Compact declarations describe exact prefixes

A supporting synced DevBase revision MUST accept an ordered `required` list with `[tier_end]` naming
the inclusive final tasks of `fast` and `pre-push`. `full` MUST use the complete list. Validation,
checking, tier execution and measurement MUST agree on the expansion. Explicit arrays MUST retain
their existing semantics.

#### Scenario: Preserve the full sequence

- **WHEN** a project declares 16 distinct required tasks and names tasks 6 and 10
- **THEN** the tiers execute the first 6, first 10 and all 16 tasks in order, one process per task
- **AND** tier execution stops on failure while measurement records each outcome and continues

#### Scenario: Reject ambiguous input

- **WHEN** compact input mixes tier arrays, has invalid or duplicate tasks, or has missing, extra,
  unknown or reversed boundaries
- **THEN** validation fails before any check task starts

#### Scenario: Independent tiers remain valid

- **WHEN** explicit arrays place a fast-only task outside pre-push with a valid full gate
- **THEN** the original task order and explicit mapping requirements remain in effect

### Requirement: Compact mappings retain selected checks

Compact gates MUST infer an omitted mapping only for a selected check with its exact generated task
already in `required`. Explicit mappings MUST take precedence. Missing selected checks and invalid
explicit mappings MUST fail validation. The selected license policy MUST remain in `pre-push` and
`full` and outside `fast`.

#### Scenario: Explicit wrapper

- **WHEN** a selected check explicitly maps to a project task in `required`
- **THEN** its mapping survives expansion without adding a generated task

#### Scenario: Missing check

- **WHEN** neither a valid explicit mapping nor an exact generated task covers a selected check
- **THEN** validation names the missing check and fails

#### Scenario: License boundary

- **WHEN** a compact declaration places the selected license task before the end of fast or after pre-push
- **THEN** the declaration fails validation
