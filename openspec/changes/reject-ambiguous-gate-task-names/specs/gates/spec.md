# Spec Delta

## ADDED Requirements

### Requirement: Explicit gate task names are validated before dispatch

Explicit `required`, `fast`, `pre-push` and `full` arrays and selected `[profile_checks]` mappings MUST be validated
before any task process starts. Validation MUST reject empty names, names containing a NUL byte, flags, assignments and
direct recursive gate entry points and report the gates file path, key and position or mapping key without echoing the
rejected value. Legal namespaced names, repeated entries, order, independent tiers and project mappings MUST stay valid.

#### Scenario: Invalid second entry rejects every entry point

- **WHEN** an explicit tier has a valid first task and an invalid second task such as a flag, assignment, NUL-containing
  name or recursive path and `gates`, `check`, `measure` or a tier runs
- **THEN** validation fails before any task starts, including `default`

#### Scenario: Unrequested tier is still validated

- **WHEN** `fast` is requested and another tier such as `pre-push` or `full` contains an invalid task name
- **THEN** validation refuses dispatch before the first `fast` task and names the other tier

#### Scenario: Selected mapping is validated

- **WHEN** a selected profile check maps to an empty, NUL-containing, flag, assignment or recursive task name
- **THEN** validation refuses dispatch and names the gates file and mapping key without echoing the value

#### Scenario: TOML-escaped NUL is rejected before argv

- **WHEN** an explicit array or selected mapping contains a TOML-escaped NUL in a task name at any position
- **THEN** every entry point rejects it before any task starts and names the file, key and position or mapping key

#### Scenario: Legal explicit declarations remain valid

- **WHEN** explicit arrays use namespaced names, repeated tasks, independent tiers and selected project wrappers
- **THEN** validation succeeds and execution keeps the declared order and mappings

#### Scenario: Check reports gates independently

- **WHEN** the manifest is missing and the gates file contains an invalid explicit task name
- **THEN** `check` fails with a `GATES:` diagnostic for the file, key and position without launching a task

#### Scenario: Diagnostics avoid rejected values

- **WHEN** validation rejects an array or mapping entry
- **THEN** the diagnostic identifies the file, key and position or mapping key and omits the rejected name
