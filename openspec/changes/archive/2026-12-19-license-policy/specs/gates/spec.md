# Gates Specification (delta)

## Purpose

Defines the shared verification tiers and commit-hook rules so projects move heavy checks out of the inner loop without
weakening the checks required before merge. This MODIFIED delta matches the foundation requirement names and places
the license policy check in `pre-push`/`full` only with no hook.

## MODIFIED Requirements

### Requirement: Verification is partitioned into three tiers

Every consuming project MUST map its checks into `fast`, `pre-push` and `full` tiers. Every check that was required
before adoption MUST remain in at least one tier, and `full` MUST contain the complete gate required before merge. The
`core.license-policy` check MUST be mapped to `pre-push` and `full` only; it MUST NOT run in `fast`, and its missing
`.venv`/cargo metadata prerequisite errors occur only in `pre-push`/`full`. A later security CI stage MAY invoke the
same `dev:check-core-license-policy` task without changing its policy semantics.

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
