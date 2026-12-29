# Spec Delta

## ADDED Requirements

### Requirement: Compact measurement observes one sequence

On a supporting synced revision, measurement MUST validate before dispatch and use one
offline Task process per full position for `[tier_end]` only. It MUST identify timing mode
and report each affected tier's first failure while continuing diagnostic collection.

#### Scenario: Inclusive boundaries

- **WHEN** compact endpoints are 6 and 10 of 16
- **THEN** 16 ordered launches yield three monotonic elapsed observations and task prefixes
- **AND** equal endpoints share the same observation

#### Scenario: Failure at position seven

- **WHEN** only the seventh task fails
- **THEN** pre-push and full retain the failure and its elapsed time, fast is unaffected
- **AND** measurement returns nonzero after all tasks while the real full gate stops at seven

#### Scenario: Independent lists

- **WHEN** explicit arrays include identical prefixes or repeated tasks
- **THEN** each occurrence runs independently in declared order
