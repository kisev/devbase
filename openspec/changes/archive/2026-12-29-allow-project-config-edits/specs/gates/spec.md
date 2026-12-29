# Spec Delta

## ADDED Requirements

### Requirement: Native project tiers retain selected checks

Tier adopters MUST define fast, pre-push and full as native Task tasks. They MUST preserve
project-specific checks and the required placement of selected checks. Project tasks MAY wrap
checks. Another component’s check MUST NOT satisfy a missing requirement. Validation MUST
identify missing tasks or invalid bindings. Measurement MUST reflect actual task order and
outcomes.

#### Scenario: Project mapping

- **WHEN** a project calls its own wrapper for a selected check and repeats an unrelated task
- **THEN** execution retains the intended order, wrapper, repetition and failure propagation

#### Scenario: Missing required task

- **WHEN** a tier is selected and a required check is missing, recursive or replaced by another generated check
- **THEN** validation names the missing or invalid requirement and fails before dispatching that
  tier

#### Scenario: Advisory audit

- **WHEN** the license audit and tiers are selected
- **THEN** it runs for reporting in pre-push and full only, and its findings do not block later
  checks

#### Scenario: Measurement

- **WHEN** a maintainer measures native tiers
- **THEN** reports show actual timings and failures, distinguishing reused evidence from new
  executions

### Requirement: Component checks work independently of tiers

A consumer without `core.gates` MUST be able to install, update and use selected checks
without defining tier tasks or mappings. DevBase MUST preserve the project’s own verification,
CI and Git hooks. Selecting or removing a component MUST NOT silently bypass required checks.

#### Scenario: No tier tasks

- **WHEN** a project excludes core.gates and calls the selected Ruff checks directly
- **THEN** setup, sync and check require no tier definitions, measurement or generated wrappers
- **AND** a failing Ruff invocation still fails and a missing tool is reported

#### Scenario: Existing tasks and hooks

- **WHEN** an independent project uses its own verify task or a Git pre-push hook
- **THEN** DevBase leaves them intact without imposing fast, pre-push or full

#### Scenario: Missing dependency

- **WHEN** a selected workflow calls a missing full task or a tier adopter loses a required check
- **THEN** verification reports the broken dependency without inferring an opt-out or adding empty tasks

## MODIFIED Requirements

### Requirement: Verification is partitioned into three tiers

The three-tier layout MUST be optional. Tier placements across components apply when
`core.gates` is selected. Then `fast`, `pre-push` and `full` MUST preserve required coverage
and `full` MUST include every pre-merge check. Only pre-push and full schedule the selected
license report. Without tiers it remains directly callable. Findings and scanner errors
MUST NOT block verification or publication.

#### Scenario: Heavy check moves to full tier

- **WHEN** a tiered project moves browser E2E, site build or the heavy license policy check into `pre-push`/`full`
- **THEN** `fast` stays shorter and `full` still runs every previously required check

#### Scenario: Dropping a required check is rejected

- **WHEN** an adopted tier mapping omits a check that existed in the project's pre-adoption full gate or omits
  a selected
  component check from `full`
- **THEN** validation fails and names the missing check

#### Scenario: License policy is not in fast

- **WHEN** `core.license-policy` is selected with tiers and the gate mapping is inspected
- **THEN** `dev:check-core-license-policy` appears in `pre-push` and `full` and does not appear in `fast`

#### Scenario: License policy prerequisites and security reuse stay scoped

- **WHEN** `.venv` or cargo metadata prerequisites for the license policy are missing, during a scheduled
  audit via `dev:check-core-license-policy`
- **THEN** the report shows unavailable evidence without failing the task or preventing subsequent checks
- **AND** later CI invocations retain the same reporting behavior

### Requirement: Full gate remains mandatory

In DevBase and projects adopting its tiers, `full` MUST be enforced before merge. Local `fast` and `pre-push`
tiers MUST NOT be treated as a substitute for `full`. When `core.license-policy` is selected, its mapped
`dev:check-core-license-policy` report MUST remain scheduled in `full` and gate validation MUST fail if the mapping or
task is missing from `full`. A favorable license verdict MUST NOT be required.

#### Scenario: Merge requires the full tier

- **WHEN** a change is proposed for merge in a project using the tiers
- **THEN** the integration path runs the `full` tier including every selected required component check and refuses
  merge when it fails

#### Scenario: Selected license check cannot disappear from full

- **WHEN** a tiered project mapping omits the selected license policy mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing license profile check

### Requirement: Tier timings are measurable

Projects using the tiers MUST be able to measure each tier and report per-task durations in a machine-readable
form, so moving a check
between tiers is based on observed time.

#### Scenario: Measurement reports tier totals

- **WHEN** the measurement command runs a project's tiers
- **THEN** it outputs each tier's total duration and each task's duration without changing source files

### Requirement: Self-hosted public tier order

DevBase MUST preserve the order, failure behavior and independent offline invocation of its
public tiers in the root Taskfile. Equivalent prefixes MAY share evidence only under the existing
verification rule.

#### Scenario: Equal measurement boundaries

- **WHEN** pre-push and full execute the same sequence on identical inputs
- **THEN** evidence may reuse the verified sequence while identifying which tier actually ran

#### Scenario: Independent public and mapped commands

- **WHEN** the public DevBase tiers run independently
- **THEN** fast completes through ty and both longer tiers then run the advisory report, tests and
  OpenSpec validation

#### Scenario: Failure and diagnosis

- **WHEN** a required check fails
- **THEN** the tier fails at that check and direct dev:check remains available for diagnosis

## REMOVED Requirements

### Requirement: Compact declarations describe exact prefixes

**Reason**: The compact tier_end declaration lives in retired gates.toml.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.

### Requirement: Compact mappings retain selected checks

**Reason**: Selected checks now map to real Task calls.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.

### Requirement: Compact measurement observes one sequence

**Reason**: The compact timing expansion no longer has an input file.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.

### Requirement: Explicit gate task names are validated before dispatch

**Reason**: The custom array dispatcher has been retired.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.

### Requirement: Selected check mappings reject foreign generated tasks

**Reason**: Profile mapping tables were retired with gates.toml.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.

### Requirement: Strict declared tiers gate selected checks in explicit arrays

**Reason**: Explicit tier arrays have been replaced by native Task definitions.

**Migration**: Use the root Taskfile tiers, preserve required placements and verify actual execution.
