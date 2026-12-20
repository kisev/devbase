# gates Specification

## Purpose

Defines the shared verification tiers and commit-hook rules so projects move heavy checks out of the inner loop without
weakening the checks required before merge.

## Requirements

### Requirement: Verification is partitioned into three tiers

Every consuming project MUST map its checks into `fast`, `pre-push` and `full` tiers. Every check required before
adoption MUST remain in at least one tier, and `full` MUST contain the complete pre-merge gate. The
`core.license-policy` check MUST be mapped to `pre-push` and `full` only, MUST NOT run in `fast`, and a later security
CI stage MAY invoke its task without changing policy semantics.

#### Scenario: Heavy check moves to full tier

- **WHEN** a project moves browser E2E, site build or the heavy license policy check into `pre-push`/`full`
- **THEN** `fast` stays shorter and `full` still runs every previously required check

#### Scenario: Dropping a required check is rejected

- **WHEN** a tier mapping omits a check that existed in the project's pre-adoption full gate or omits a selected
  component check from `full`
- **THEN** validation fails and names the missing check

#### Scenario: License policy is not in fast

- **WHEN** `core.license-policy` is selected and the generated gate mapping is inspected
- **THEN** `dev:check-core-license-policy` appears in `pre-push` and `full` and does not appear in `fast`

#### Scenario: License policy prerequisites and security reuse stay scoped

- **WHEN** `.venv` or cargo metadata prerequisites for the license policy are missing, or a later security CI stage
  invokes `dev:check-core-license-policy`
- **THEN** prerequisite errors occur only in `pre-push`/`full` and the later invocation keeps the same license policy
  semantics

### Requirement: Commit hooks are deterministic and file-scoped

`pre-commit` MUST run only deterministic checks scoped to staged files. Generative LLM or OCR review MUST NOT run in
`pre-commit` or `pre-push` as a blocking hook; such review belongs to a separate review stage. The heavy license
policy check MUST NOT have a `pre-commit` hook snippet; `templates/hooks/core.license-policy.yml` MUST be absent and
deleted, and commit hooks MUST NOT invoke the license pack or scan dependency manifests.

#### Scenario: No generative review blocks a commit

- **WHEN** a repository using DevBase hooks commits a staged change
- **THEN** no LLM or OCR review process is invoked by the commit hook

#### Scenario: Staged-file scoping is preserved

- **WHEN** only Python files are staged
- **THEN** file-scoped hook jobs for other languages do not run on the staged set

#### Scenario: License policy is not a commit hook

- **WHEN** DevBase or a consuming project renders hooks with `core.license-policy` selected
- **THEN** no `license-policy` hook job exists and committing dependency manifests does not run the heavy license scan

### Requirement: Full gate remains mandatory

The `full` tier MUST be the gate enforced before merging in CI or the integration queue. Local `fast` and `pre-push`
tiers MUST NOT be treated as a substitute for `full`. When `core.license-policy` is selected, its mapped
`dev:check-core-license-policy` task MUST remain required in `full` and gate validation MUST fail if the mapping or
task is missing from `full`.

#### Scenario: Merge requires the full tier

- **WHEN** a change is proposed for merge
- **THEN** the integration path runs the `full` tier including every selected required component check and refuses
  merge when it fails

#### Scenario: Selected license check cannot disappear from full

- **WHEN** a project mapping omits the selected license policy mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing license profile check

### Requirement: Gate evidence includes executed checks and outcomes

A green baseline MUST be based on the actual execution of required lint, format, type, validation and test commands, not
only on unit tests or configuration validation. Any failing required command MUST fail the corresponding tier and MUST be
fixed or explicitly recorded before adoption.

#### Scenario: Formatting failure blocks the baseline

- **WHEN** `ruff format --check` reports an unformatted file in DevBase
- **THEN** the relevant gate is not recorded as green until the finding is fixed and the command is rerun successfully

#### Scenario: Type or lint failure cannot be hidden by unit tests

- **WHEN** unit tests pass but a required type or lint command fails
- **THEN** the baseline remains non-green and names the failed command rather than claiming that all checks passed

### Requirement: Tier timings are measurable

Projects MUST be able to measure each tier and report per-task durations in a machine-readable form, so moving a check
between tiers is based on observed time.

#### Scenario: Measurement reports tier totals

- **WHEN** the measurement command runs a project's tiers
- **THEN** it outputs each tier's total duration and each task's duration without changing source files
