# Spec Delta

## MODIFIED Requirements

### Requirement: Verification is partitioned into three tiers

Every consuming project MUST map its checks into `fast`, `pre-push` and `full` tiers. Every check required before
adoption MUST remain in at least one tier, and `full` MUST contain the complete pre-merge gate. Selected
`core.license-policy` MUST run for reporting in `pre-push` and `full` only. From supporting revisions
after 0.3.0 its findings and scanner errors MUST NOT block any tier or publication.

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

- **WHEN** `.venv` or cargo metadata prerequisites for the license policy are missing, during a scheduled audit via `dev:check-core-license-policy`
- **THEN** the report shows unavailable evidence without failing the task or preventing subsequent checks
- **AND** later CI invocations retain the same reporting behavior

### Requirement: Full gate remains mandatory

The `full` tier MUST be the gate enforced before merging in CI or the integration queue. Local `fast` and `pre-push`
tiers MUST NOT be treated as a substitute for `full`. When `core.license-policy` is selected, its mapped
`dev:check-core-license-policy` report MUST remain scheduled in `full` and gate validation MUST fail if the mapping or
task is missing from `full`. A favorable license verdict MUST NOT be required.

#### Scenario: Merge requires the full tier

- **WHEN** a change is proposed for merge
- **THEN** the integration path runs the `full` tier including every selected required component check and refuses
  merge when it fails

#### Scenario: Selected license check cannot disappear from full

- **WHEN** a project mapping omits the selected license policy mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing license profile check

## ADDED Requirements

### Requirement: Advisory scope stays local to the audit

DevBase MUST preserve the exit behavior of unrelated required commands on supporting synced
revisions after 0.3.0. Incomplete license analysis MUST remain visible when a public tier succeeds.
This exception applies to license reporting only.

#### Scenario: Regression for the three affected paths

- **WHEN** a disposable project runs check, pre-push and full with a reported conflict or a failed scanner
- **THEN** all three reach the product tests and record the license warning
- **AND** changing only a product test to fail makes each applicable command fail
