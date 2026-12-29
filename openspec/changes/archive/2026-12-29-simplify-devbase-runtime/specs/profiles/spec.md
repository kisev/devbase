# Spec Delta

## ADDED Requirements

### Requirement: Direct execution of literal checks

On a supporting synced revision following 0.3.0, a selected literal check such as Ruff lint,
Ruff format verification or Tombi format verification MUST reach its tool once from the public
check task without another Task invocation. It MUST preserve the project root, literal arguments,
environment, output streams and success or failure. Existing project overrides and ordered gate
execution MUST retain precedence. Literal dispatch MUST NOT require added tools or online provisioning.

#### Scenario: Direct Ruff check from a consumer

- **WHEN** a project with a space in its path runs task --offline dev:check-python-ruff-check
- **THEN** the selected lint command runs once in the project root with arguments check and dot
- **AND** no nested Task process or generated Taskfile is needed for that invocation

#### Scenario: Tool failure

- **WHEN** the selected executable is missing or returns a failure
- **THEN** the public check fails with actionable diagnostics and a real gate stops at that position

#### Scenario: Complex command keeps native behavior

- **WHEN** a command depends on quoting, pipelines, expansion or a project wrapper
- **THEN** its arguments, working directory, output, failure and ordering match the previous supported behavior
- **AND** a failing gofmt command cannot be mistaken for an empty successful listing

#### Scenario: Refusal before tool launch

- **WHEN** selection excludes a requested check or the verified runtime is missing, stale or altered
- **THEN** the request fails before the tool executes and never attempts a network repair

### Requirement: Native hook tool selection

On a supporting revision after 0.3.0, DevBase MUST use a pinned prek for selected hooks and
replace the core hook bundle and validation check with `core.prek` and `core.prek-validate`.
Projects MUST be able to exclude the core bundle without losing an independently selected hook.
The validator MUST check the root configuration explicitly when required.

#### Scenario: An independent hook still runs

- **WHEN** a project excludes the core hook bundle and selects Ruff hooks
- **THEN** the delivered configuration runs the selected Ruff checks without core-only jobs
- **AND** the project receives the necessary hook tool and instructions

#### Scenario: The expected file is absent

- **WHEN** a project with mandatory hook validation has no root `.pre-commit-config.yaml`
- **THEN** validation fails even if discovery would have found zero configurations
